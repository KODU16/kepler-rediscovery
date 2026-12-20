"""Evaluate symbolic ellipse and equal-area candidates on held-out Mars dates."""

from pathlib import Path
import csv
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.extend([str(ROOT / "stage5"), str(ROOT / "stage34")])
from reconstruct import predict
from evaluate import reduce_terms, geometry

DATA = ROOT / "data" / "D4_v2"
MODELS = ROOT / "results" / "stage7" / "historical_models.json"
OUT = ROOT / "results" / "stage8" / "heldout_laws.csv"


def load_dates():
    with (DATA / "mars_equatorial.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    rows = sorted((r for r in rows if not r["source_review"]), key=lambda r: r["date_label"])
    dates = np.array([(np.datetime64(r["date_label"]) - np.datetime64("1582-01-01")).astype(int)
                      for r in rows], dtype=float)
    return rows, dates


def area_cv(xy, dates):
    steps = np.diff(dates)
    cross = xy[:-1, 0] * xy[1:, 1] - xy[:-1, 1] * xy[1:, 0]
    rates = cross / (2 * steps)
    mean = float(np.mean(rates))
    return float(np.std(rates) / abs(mean)), float(np.min(rates)), float(np.max(rates))


def main():
    models = json.loads(MODELS.read_text(encoding="utf-8"))
    _, dates = load_dates()
    cut = round(0.8 * len(dates))
    rows = []
    for harmonics in (2, 3, 4):
        model = models[f"extended_{harmonics}_687.0"]
        _, mars = predict(model, dates)
        xy = mars @ np.asarray(model["axes"])
        shape = reduce_terms(model["shape"])
        ellipse = geometry(shape, xy[cut:])
        area = reduce_terms(model["area"])
        ratio_gap = np.nan
        if set(area) == {(0, 3), (1, 2), (4,)}:
            ratio_gap = abs(-area[(1, 2)] / area[(0, 3)] - 1)
        cv, low, high = area_cv(xy[cut:], dates[cut:])
        rows.append(dict(harmonics=harmonics, n_train=cut, n_test=len(dates)-cut,
                         mars_period_days=model["periods"][1],
                         ellipse_formula=" + ".join(f"{v:+.9g}*" + ("*".join(f"u{i}" for i in k) or "1")
                                                     for k, v in shape.items()),
                         eccentricity=ellipse.get("e"), focus_offset_au=ellipse.get("focus_au"),
                         radial_rmse_au=ellipse.get("radial_rmse_au"),
                         area_formula_terms=str(area), area_coefficient_gap=ratio_gap,
                         heldout_area_rate_cv=cv, heldout_area_rate_min=low,
                         heldout_area_rate_max=high))
    with OUT.open("w", encoding="utf-8-sig", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
