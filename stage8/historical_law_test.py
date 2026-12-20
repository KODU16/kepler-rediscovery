"""Test ellipse and equal-area rediscovery with historically known periods."""

from pathlib import Path
import csv
import json
import sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.extend([str(ROOT / "stage5"), str(ROOT / "stage34"), str(ROOT / "stage7")])
from masked_fit import (DATA, OUT, initial_params, fit_model, predicted_table,
                        wrap_degrees, ray, STAR_RAYS)
from compact import symbolic, rms, geometry, reduce_terms


def heldout_errors(params, rows):
    t0 = rows.time_min.to_numpy(float)
    t1 = rows.time_max.to_numpy(float)
    grid = np.concatenate([t0 + (t1 - t0) * q for q in np.linspace(0, 1, 5)])
    pred = predicted_table(params, grid)
    errors = {}
    for kind in ("mars_dec", "mars_ra", "sun_lon", "star_sep"):
        part = rows[rows.quantity == kind].reset_index(drop=True)
        if part.empty:
            continue
        a = part.time_min.to_numpy(float)
        b = part.time_max.to_numpy(float)
        n = len(part)
        grid = np.concatenate([a + (b - a) * q for q in np.linspace(0, 1, 5)])
        pred = predicted_table(params, grid)
        result = []
        for i, (_, row) in enumerate(part.iterrows()):
            ix = np.arange(i, 5 * n, n)
            if kind == "star_sep":
                if row.star_name not in STAR_RAYS:
                    continue
                target = ray(STAR_RAYS[row.star_name][None, :])[0]
                mars = ray(np.c_[pred["mars_ra"][ix], pred["mars_dec"][ix]])
                estimate = np.degrees(np.arccos(np.clip(mars @ target, -1, 1))).mean()
                delta = estimate - row.value
            elif kind in ("mars_ra", "sun_lon"):
                values = pred[kind][ix]
                estimate = np.degrees(np.arctan2(np.mean(np.sin(np.radians(values))),
                                                  np.mean(np.cos(np.radians(values))))) % 360
                delta = wrap_degrees(estimate - row.value)
            else:
                delta = float(np.mean(pred[kind][ix])) - row.value
            result.append(float(delta))
        if result:
            errors[kind + "_rms_deg"] = rms(np.asarray(result))
    return errors


def main():
    observations = pd.read_csv(DATA / "weighted_observations.csv")
    observations = observations[(observations.available == 1) & (observations.quality_level != "E") &
        observations.quantity.isin(["mars_dec", "mars_ra", "sun_lon", "star_sep"])].copy()
    dates = np.array(sorted(observations.date_label.unique()))
    cut = round(0.8 * len(dates))
    held_dates = set(dates[cut:])
    is_test = observations.date_label.isin(held_dates).to_numpy()
    train = observations.loc[~is_test].copy()
    test = observations.loc[is_test].copy()
    initial = initial_params()
    periods = pd.read_csv(ROOT / "data" / "historical_knowledge" / "pre1600_planet_periods.csv")
    mars_prior = float(periods.loc[periods.body == "Mars", "derived_sidereal_period_days"].iloc[0])
    max_nfev = int(__import__("os").environ.get("LAW_TEST_MAX_NFEV", "800"))
    fit = fit_model(train, initial, True, max_nfev, earth_center=365.25,
                    earth_sigma=0.10, mars_center=mars_prior, mars_sigma=0.10)
    n = 3 * (2 * 2 + 1)
    model = dict(epoch=0.0, h=2, periods=[fit.x[0], fit.x[1]],
                 earth=fit.x[2:2+n].reshape(-1, 3).tolist(),
                 mars=fit.x[2+n:2+2*n].reshape(-1, 3).tolist())
    train_dates = (pd.to_datetime(dates[:cut]) - pd.Timestamp("1582-01-01")).days.to_numpy(float)
    test_days = (pd.to_datetime(dates[cut:]) - pd.Timestamp("1582-01-01")).days.to_numpy(float)
    cfg = dict(degree=3, max_terms=4, batch=512, penalty=1e-6)
    symbolic(model, cfg, train_dates)
    _, mars = __import__("reconstruct").predict(model, test_days)
    xy = mars @ np.asarray(model["axes"])
    ellipse = geometry(reduce_terms(model["shape"]), xy)
    time = test_days
    cross = xy[:-1, 0] * xy[1:, 1] - xy[:-1, 1] * xy[1:, 0]
    area_rate = cross / (2 * np.diff(time))
    metrics = heldout_errors(fit.x, test)
    result = dict(n_dates=len(dates), n_train_dates=cut, n_test_dates=len(dates)-cut,
        n_train_rows=len(train), n_test_rows=len(test), period_source="Copernicus 1543 Book V",
        earth_period_days=float(fit.x[0]), mars_period_days=float(fit.x[1]),
        prior_center_days=mars_prior, prior_sigma_days=0.10,
        available_historical_period_priors=periods[["body", "derived_sidereal_period_days"]].to_dict("records"),
        success=bool(fit.success),
        nfev=int(fit.nfev), cost=float(fit.cost), message=fit.message,
        shape_formula=str(reduce_terms(model["shape"])), area_formula=str(reduce_terms(model["area"])),
        ellipse=ellipse, area_rate_cv=float(np.std(area_rate)/abs(np.mean(area_rate))),
        area_rate_min=float(np.min(area_rate)), area_rate_max=float(np.max(area_rate)),
        holdout_observation_errors=metrics)
    target = OUT / "historical_law_test.json"
    target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
