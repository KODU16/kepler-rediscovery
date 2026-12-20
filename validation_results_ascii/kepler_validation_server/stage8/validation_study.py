"""Run prior, initialization, date-holdout, and dispute sensitivity checks."""

from pathlib import Path
import os
import json

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
import pandas as pd
from masked_fit import (ROOT, DATA, OUT, initial_params, load_observations,
                        fit_model, predicted_table, wrap_degrees, STAR_RAYS, ray)


def modes():
    """Create prespecified dispute treatments from the frozen observation table."""
    base = pd.read_csv(DATA / "weighted_observations.csv")
    base = base[base.quantity.isin(["mars_dec", "mars_ra", "sun_lon", "star_sep"])].copy()
    yield "weighted_noE", base[base.quality_level != "E"].copy()
    yield "weighted_all", base.copy()
    equal = base.copy()
    equal["weight"] = 1.0
    yield "equal_all", equal
    half = base.copy()
    half.loc[half.quality_level == "E", "weight"] = half.loc[half.quality_level == "E", "weight"] * 0.5
    yield "E_half_weight", half


def randomized_initial(base, seed):
    rng = np.random.default_rng(seed)
    result = base.copy()
    result[0] = rng.uniform(300, 450)
    mars_starts = np.array([520, 580, 630, 680, 730, 780, 840, 920], dtype=float)
    result[1] = mars_starts[seed % len(mars_starts)] + rng.normal(0, 12)
    scale = rng.uniform(0.8, 1.2, size=len(result) - 2)
    result[2:] *= scale
    return result


def evaluate_holdout(params, held):
    t = held.time_min.to_numpy(float) + (held.time_max.to_numpy(float) - held.time_min.to_numpy(float)) / 2
    pred = predicted_table(params, t)
    errors = {}
    for kind in ("mars_dec", "mars_ra", "sun_lon", "star_sep"):
        part = held[held.quantity == kind]
        if part.empty:
            continue
        ix = np.flatnonzero(held.quantity.to_numpy() == kind)
        actual = part.value.to_numpy(float)
        if kind == "star_sep":
            values = []
            for j, (_, row) in enumerate(part.iterrows()):
                if row.star_name not in STAR_RAYS:
                    continue
                target = ray(STAR_RAYS[row.star_name][None, :])[0]
                mars = ray(np.array([[pred["mars_ra"][ix[j]], pred["mars_dec"][ix[j]]]]))[0]
                values.append(np.degrees(np.arccos(np.clip(mars @ target, -1, 1))) - actual[j])
            err = np.asarray(values)
        else:
            err = pred[kind][ix] - actual
            if kind in ("mars_ra", "sun_lon"):
                err = wrap_degrees(err)
        if len(err):
            errors[f"{kind}_rms_deg"] = float(np.sqrt(np.mean(err * err)))
    return errors


def solve_task(task):
    name, obs, split, train_index, test_index, seed, no_prior, max_nfev = task
    print(f"[start] mode={name} split={split} seed={seed} n_train={len(train_index)} n_test={len(test_index)}", flush=True)
    train = obs.iloc[train_index].copy()
    initial = randomized_initial(initial_params(), seed)
    result = fit_model(train, initial, not no_prior, max_nfev)
    row = dict(mode=name, split=split, seed=seed, n_train=len(train), n_test=len(test_index),
               use_period_prior=not no_prior, success=bool(result.success), nfev=result.nfev,
               cost=float(result.cost), earth_period_days=float(result.x[0]),
               mars_period_days=float(result.x[1]), message=result.message)
    if len(test_index):
        row.update(evaluate_holdout(result.x, obs.iloc[test_index].copy()))
    return row


def main():
    max_nfev = int(os.environ.get("VALIDATION_MAX_NFEV", "300"))
    workers = int(os.environ.get("VALIDATION_WORKERS", str(min(8, os.cpu_count() or 1))))
    seeds = int(os.environ.get("VALIDATION_STARTS", "8"))
    folds = int(os.environ.get("VALIDATION_FOLDS", "5"))
    all_tasks = []
    base = initial_params()
    for name, obs in modes():
        # Compare multiple initial periods with the 687-day period prior removed.
        for seed in range(seeds):
            all_tasks.append((name, obs, "multistart_no_prior", np.arange(len(obs)), np.array([], int),
                              93000 + seed, True, max_nfev))
        # Hold out contiguous time blocks. All records from a date stay together.
        dates = np.array(sorted(obs.date_label.unique()))
        date_blocks = np.array_split(dates, folds)
        for fold, block in enumerate(date_blocks):
            test_mask = obs.date_label.isin(block).to_numpy()
            train = np.flatnonzero(~test_mask)
            test = np.flatnonzero(test_mask)
            all_tasks.append((name, obs, f"date_fold_{fold + 1}", train, test,
                              94000 + fold, True, max_nfev))
    print(f"[validation] submit tasks={len(all_tasks)} workers={workers} max_nfev={max_nfev} starts={seeds} folds={folds}", flush=True)
    rows = [None] * len(all_tasks)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(solve_task, task): idx for idx, task in enumerate(all_tasks)}
        for done, fut in enumerate(as_completed(futures), 1):
            idx = futures[fut]
            row = fut.result()
            rows[idx] = row
            print(f"[validation {done}/{len(all_tasks)}] mode={row['mode']} split={row['split']} seed={row['seed']} "
                  f"success={row['success']} nfev={row['nfev']} cost={row['cost']:.4g} "
                  f"pe={row['earth_period_days']:.3f} pm={row['mars_period_days']:.3f}", flush=True)
    out = OUT / "validation"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "runs.csv", index=False, encoding="utf-8-sig")
    manifest = dict(modes=4, starts_per_mode=seeds, folds=folds, tasks=len(all_tasks),
                    max_nfev=max_nfev, workers=workers, seed_policy="93000+start; 94000+fold",
                    splits="contiguous date blocks, all same-date observations held together",
                    period_prior="disabled for all validation fits")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    frame = pd.DataFrame(rows)
    summary = frame.groupby(["mode", "split"]).agg({
        "success": ["size", "sum"],
        "mars_period_days": ["median", "min", "max"],
        "cost": ["median"],
        "mars_ra_rms_deg": ["median"],
        "mars_dec_rms_deg": ["median"],
        "star_sep_rms_deg": ["median"]})
    summary.columns = ["n", "success", "mars_period_median", "mars_period_min",
                       "mars_period_max", "cost_median", "mars_ra_test_rms_median",
                       "mars_dec_test_rms_median", "star_test_rms_median"]
    summary = summary.reset_index()
    summary.to_csv(out / "summary.csv", index=False, encoding="utf-8-sig")
    print(json.dumps(manifest))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
