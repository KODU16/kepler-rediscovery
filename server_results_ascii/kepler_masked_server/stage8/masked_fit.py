"""Fit periodic Earth and Mars paths with incomplete historical observations."""

from pathlib import Path
import os
import json
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "D4_v2"
OUT = ROOT / "results" / "stage8"


def basis(t, period, harmonics=2):
    angle = 2 * np.pi * np.outer(t, np.arange(1, harmonics + 1)) / period
    return np.column_stack([np.ones(len(t)), np.cos(angle), np.sin(angle)]).reshape(len(t), -1)


def unit(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def directions(params, t, harmonics=2):
    pe, pm = params[:2]
    n = 3 * (2 * harmonics + 1)
    earth = basis(t, pe, harmonics) @ params[2:2 + n].reshape(-1, 3)
    mars = basis(t, pm, harmonics) @ params[2 + n:2 + 2 * n].reshape(-1, 3)
    sun = unit(-earth)
    mars_sight = unit(mars - earth)
    return sun, mars_sight


def wrap_degrees(x):
    return (x + 180.0) % 360.0 - 180.0


STAR_RAYS = {
    # Fixed reference-star coordinates used by the existing historical audit.
    "Regulus": np.array([146 + 33 / 60 + 45 / 3600, 13 + 57 / 60 + 40 / 3600]),
    "Spica": np.array([195 + 52 / 60 + 50 / 3600, -8 - 57.5 / 60]),
}


def ray(angles):
    ra, dec = np.radians(angles).T
    return np.c_[np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)]


def predicted_table(params, t):
    sun, mars = directions(params, t)
    sun_ra = np.degrees(np.arctan2(sun[:, 1], sun[:, 0])) % 360
    sun_dec = np.degrees(np.arcsin(sun[:, 2]))
    mars_ra = np.degrees(np.arctan2(mars[:, 1], mars[:, 0])) % 360
    mars_dec = np.degrees(np.arcsin(mars[:, 2]))
    # Convert the model's equatorial solar direction to historical ecliptic longitude.
    eps = np.radians(23.5)
    x = sun[:, 0]
    y = sun[:, 1] * np.cos(eps) + sun[:, 2] * np.sin(eps)
    sun_lon = np.degrees(np.arctan2(y, x)) % 360
    return dict(sun_ra=sun_ra, sun_dec=sun_dec, mars_ra=mars_ra,
                mars_dec=mars_dec, sun_lon=sun_lon)


def initial_params():
    models = json.loads((ROOT / "results" / "stage7" / "historical_models.json").read_text())
    model = models.get("extended_2_free")
    if model is None:
        raise RuntimeError("extended_2_free is required as a masked-fit initializer")
    return np.r_[model["periods"], np.asarray(model["earth"], dtype=float).ravel(),
                 np.asarray(model["mars"], dtype=float).ravel()]


def load_observations(mode):
    d = pd.read_csv(DATA / "weighted_observations.csv")
    if mode == "weighted_noE":
        d = d[d.quality_level != "E"]
    elif mode == "equal_all":
        d = d.copy()
        d["weight"] = 1.0
    elif mode == "strict":
        d = d[d.quality_level.isin(["A", "B"])]
    return d[d.quantity.isin(["mars_dec", "mars_ra", "sun_lon", "star_sep"])].copy()


def residuals(params, obs):
    # Evaluate five quadrature nodes in each allowed interval. This marginalizes
    # unknown clock time instead of replacing it with an exact timestamp.
    t_min = obs.time_min.to_numpy(float)
    t_max = obs.time_max.to_numpy(float)
    n_obs = len(obs)
    t_grid = np.concatenate([t_min + (t_max - t_min) * q for q in np.linspace(0, 1, 5)])
    pred_grid = predicted_table(params, t_grid)
    values = obs.value.to_numpy(float)
    scales = obs.sigma.to_numpy(float)
    weights = np.sqrt(obs.weight.to_numpy(float))
    result = np.empty(n_obs, dtype=float)
    for i, (kind, value, scale, weight) in enumerate(zip(obs.quantity, values, scales, weights)):
        block = slice(i, 5 * n_obs, n_obs)
        if kind == "star_sep":
            star_name = obs.iloc[i]["star_name"]
            if star_name not in STAR_RAYS:
                result[i] = 0.0
                continue
            target = ray(STAR_RAYS[star_name][None, :])[0]
            mars = ray(np.c_[pred_grid["mars_ra"][block], pred_grid["mars_dec"][block]])
            predicted = np.degrees(np.arccos(np.clip(mars @ target, -1, 1))).mean()
            result[i] = np.radians(predicted - value) / np.radians(scale) * weight
            continue
        values_at_nodes = pred_grid[kind][block]
        if kind in ("mars_ra", "sun_lon"):
            predicted = np.degrees(np.arctan2(np.mean(np.sin(np.radians(values_at_nodes))),
                                              np.mean(np.cos(np.radians(values_at_nodes))))) % 360
            delta = wrap_degrees(predicted - value)
        elif kind == "mars_dec":
            delta = float(np.mean(values_at_nodes)) - value
        else:
            delta = 0.0
        result[i] = np.radians(delta) / np.radians(scale) * weight
    # Weak period priors keep declination-only dates from producing an arbitrary
    # long-period solution while allowing the observations to move the fit.
    result = np.r_[result, (params[0] - 365.25) / 80.0, (params[1] - 687.0) / 120.0]
    return result


_JAC_OBS = None


def _init_jac_worker(obs):
    global _JAC_OBS
    _JAC_OBS = obs


def _jac_eval(x):
    return residuals(x, _JAC_OBS)


def make_parallel_jac(lower, upper, pool, rel_step=None):
    """Finite-difference Jacobian matching scipy's default '2-point' scheme."""
    from scipy.optimize._numdiff import _compute_absolute_step, _adjust_scheme_to_bounds

    def jac(x, _obs=None):
        f0 = residuals(x, _JAC_OBS if _JAC_OBS is not None else _obs)
        h = _compute_absolute_step(rel_step, x, "2-point")
        h, _ = _adjust_scheme_to_bounds(x, h, 1, "1-sided", lower, upper)
        xs, dxs = [], []
        for i in range(x.size):
            xx = x.copy()
            xx[i] = x[i] + h[i]
            xs.append(xx)
            dxs.append(xx[i] - x[i])
        cols = pool.map(_jac_eval, xs)
        J = np.empty((f0.size, x.size))
        for i, col in enumerate(cols):
            J[:, i] = (col - f0) / dxs[i]
        return J

    return jac


def fit(mode):
    print(f"[mode={mode}] start obs={len(load_observations(mode))}", flush=True)
    obs = load_observations(mode)
    initial = initial_params()
    lower = np.r_[180.0, 400.0, np.full(len(initial) - 2, -5.0)]
    upper = np.r_[1200.0, 1200.0, np.full(len(initial) - 2, 5.0)]
    max_nfev = int(os.environ.get("MASKED_MAX_NFEV", "800"))
    verbose = int(os.environ.get("MASKED_VERBOSE", "0"))
    jac_workers = int(os.environ.get("MASKED_JAC_WORKERS", "1"))
    pool = None
    jac = None
    if jac_workers > 1:
        pool = mp.Pool(processes=jac_workers, initializer=_init_jac_worker, initargs=(obs,))
        jac = make_parallel_jac(lower, upper, pool)
        print(f"[mode={mode}] parallel jac workers={jac_workers}", flush=True)
    try:
        result = least_squares(residuals, initial, jac=jac, args=(obs,), bounds=(lower, upper),
                               max_nfev=max_nfev, x_scale="jac", loss="soft_l1", f_scale=1.0,
                               verbose=verbose)
    finally:
        if pool is not None:
            pool.close()
            pool.join()
    t = obs.time_min.to_numpy(float) + (obs.time_max.to_numpy(float) - obs.time_min.to_numpy(float)) / 2
    pred = predicted_table(result.x, t)
    rows = []
    for kind in ["mars_dec", "mars_ra", "sun_lon", "star_sep"]:
        part = obs[obs.quantity == kind]
        if part.empty:
            continue
        ix = np.flatnonzero(obs.quantity.to_numpy() == kind)
        actual = part.value.to_numpy(float)
        if kind == "star_sep":
            error = []
            for j, (_, row) in enumerate(part.iterrows()):
                if row.star_name not in STAR_RAYS:
                    continue
                target = ray(STAR_RAYS[row.star_name][None, :])[0]
                mars = ray(np.array([[pred["mars_ra"][ix[j]], pred["mars_dec"][ix[j]]]]))[0]
                error.append(np.degrees(np.arccos(np.clip(mars @ target, -1, 1))) - actual[j])
            error = np.asarray(error)
        else:
            estimate = pred[kind][ix]
            error = wrap_degrees(estimate - actual) if kind != "mars_dec" else estimate - actual
        if not len(error):
            continue
        rows.append(dict(mode=mode, quantity=kind, n=len(part), rms_deg=float(np.sqrt(np.mean(error * error))),
                         median_abs_deg=float(np.median(np.abs(error)))))
    rows.append(dict(mode=mode, quantity="fit", n=len(obs), rms_standardized=float(np.sqrt(np.mean(result.fun ** 2))),
                     earth_period_days=float(result.x[0]), mars_period_days=float(result.x[1]),
                     optimizer_cost=float(result.cost), success=bool(result.success),
                     message=result.message))
    print(f"[mode={mode}] done nfev={result.nfev} cost={result.cost:.6g} success={result.success} "
          f"pe={result.x[0]:.4f} pm={result.x[1]:.4f}", flush=True)
    return rows


if __name__ == "__main__":
    modes = ("weighted", "weighted_noE", "equal_all", "strict")
    # Each mode is independent. Separate processes use all available cores
    # without allowing BLAS to oversubscribe every worker.
    workers = int(os.environ.get("MASKED_WORKERS", str(min(4, os.cpu_count() or 1))))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        batches = list(pool.map(fit, modes))
    rows = [row for batch in batches for row in batch]
    pd.DataFrame(rows).to_csv(OUT / "masked_fit.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string(index=False))
