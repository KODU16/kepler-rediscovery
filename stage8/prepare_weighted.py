"""Build a masked historical table and run weighted period sensitivity checks."""

from pathlib import Path
import csv
import json
import math
import re
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "D4_v2"
OUT = ROOT / "results" / "stage8"
OUT.mkdir(parents=True, exist_ok=True)


def read(name):
    return pd.read_csv(DATA / f"{name}.csv")


def time_interval(date_label, text, review, quantity):
    """Convert clock text to a conservative fractional-day interval."""
    base = (pd.Timestamp(date_label) - pd.Timestamp("1582-01-01")).days
    value = str(text)
    match = re.search(r"(\d{1,2})(?:\s*[: ]\s*(\d{1,2}))?", value)
    if match is None:
        half = 1.0 if any(x in str(review) for x in ("boundary", "calendar")) else 0.5
        return base - half, base + half
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    if "P.M" in value.upper() and hour < 12:
        hour += 12
    fraction = (hour + minute / 60) / 24
    half = 1 / 48 if quantity != "sun_lon" else 0.5
    if any(x in str(review) for x in ("boundary", "calendar")):
        half = max(half, 0.5)
    return base + fraction - half, base + fraction + half


def quality_for_date(date_label, rows, equatorial, stars):
    """Assign a training tier without discarding uncertain dates."""
    notes = "|".join(str(x) for x in rows["review"].dropna())
    has_eq = date_label in equatorial
    has_star = date_label in stars
    diagnostic = int(rows["diagnostic"].eq(1).any())
    has_clock = rows["clock_candidate"].notna().any()
    conflict = any(word in notes for word in ("conflict", "incomplete", "quality_warning"))
    if conflict:
        level, weight = "E", 0.05
    elif has_eq and has_clock and diagnostic:
        level, weight = "A", 1.0
    elif has_eq or has_star:
        level, weight = "B", 0.5
    elif diagnostic:
        level, weight = "C", 0.25
    else:
        level, weight = "D", 0.10
    return level, weight, has_eq, has_star, has_clock


def build_tables():
    records = read("mars_records")
    equatorial = set(read("mars_equatorial")["date_label"])
    stars = set(read("star_separations")["date_label"])
    rows = []
    qualities = []
    for date_label, group in records.groupby("date_label", sort=True):
        level, weight, has_eq, has_star, has_clock = quality_for_date(date_label, group, equatorial, stars)
        review = "|".join(sorted({str(x) for x in group["review"].dropna()}))
        qualities.append(dict(date_label=date_label, quality_level=level,
                              base_weight=weight, n_raw=len(group),
                              n_diagnostic=int(group["diagnostic"].eq(1).sum()),
                              has_equatorial=int(has_eq), has_star_separation=int(has_star),
                              has_clock=int(has_clock), review=review))
        # Keep every raw declination as a masked long-table observation.
        for _, row in group.iterrows():
            if pd.notna(row["dec_candidate"]):
                sigma = 2.0 if row["diagnostic"] == 1 else 5.0
                t0, t1 = time_interval(date_label, row["time_text"], row["review"], "mars_dec")
                rows.append(dict(date_label=date_label, observation_id=f"mars_{int(row['row']):04d}",
                                 quantity="mars_dec", value=float(row["dec_candidate"]),
                                 unit="deg", sigma=sigma, available=1, duplicate_of="",
                                 source_type="raw_declination", quality_level=level,
                                 weight=weight, review=str(row["review"] or ""),
                                 time_text=str(row["time_text"] or ""),
                                 time_min=t0, time_max=t1, star_name="", conflict_group=""))
    eq = read("mars_equatorial")
    for _, row in eq.iterrows():
        level = next(q["quality_level"] for q in qualities if q["date_label"] == row.date_label)
        weight = next(q["base_weight"] for q in qualities if q["date_label"] == row.date_label)
        for quantity in ("mars_ra", "mars_dec"):
            t0, t1 = time_interval(row.date_label, row["clock"], row["source_review"], quantity)
            duplicate_of = ""
            available = 1
            if quantity == "mars_dec":
                matching = [f"mars_{int(raw['row']):04d}" for _, raw in records[records.date_label == row.date_label].iterrows()
                            if pd.notna(raw["dec_candidate"]) and
                            abs(float(raw["dec_candidate"]) - float(row["dec_deg"])) < 0.02]
                if matching:
                    duplicate_of = "|".join(matching)
                    available = 0
            rows.append(dict(date_label=row.date_label, observation_id=f"eq_{row.date_label}_{quantity}",
                             quantity=quantity, value=float(row["ra_deg" if quantity == "mars_ra" else "dec_deg"]),
                             unit="deg", sigma=1.5, available=available, duplicate_of=duplicate_of,
                             source_type="equatorial_reduction",
                             quality_level=level, weight=weight, review=str(row["source_review"] or ""),
                             time_text=str(row["clock"] or ""), time_min=t0, time_max=t1,
                             star_name="", conflict_group=""))
    star = read("star_separations")
    for i, row in star.iterrows():
        q = next(q for q in qualities if q["date_label"] == row.date_label)
        t0, t1 = time_interval(row.date_label, row["time_label"], "", "star_sep")
        rows.append(dict(date_label=row.date_label, observation_id=f"star_{i:04d}",
                         quantity="star_sep", value=float(row["degrees"]), unit="deg", sigma=0.10,
                         available=1, duplicate_of="", source_type="star_separation", quality_level=q["quality_level"],
                         weight=q["base_weight"] * 0.5, review="", time_text=str(row["time_label"]),
                         time_min=t0, time_max=t1, star_name=str(row["star"]), conflict_group=""))
    # Historical solar longitudes are separate table values, so retain them as
    # a masked observation type rather than merging them into Mars rows.
    solar = read("sun_longitude")
    for i, row in solar.iterrows():
        if row.date_label not in {q["date_label"] for q in qualities}:
            continue
        q = next(q for q in qualities if q["date_label"] == row.date_label)
        t0, t1 = time_interval(row.date_label, "", "", "sun_lon")
        rows.append(dict(date_label=row.date_label, observation_id=f"sun_{i:04d}",
                         quantity="sun_lon", value=float(row["longitude_deg"]), unit="deg",
                         sigma=0.25, available=1, duplicate_of="", source_type="historical_solar_table",
                         quality_level=q["quality_level"], weight=q["base_weight"] * 0.5,
                         review="", time_text="", time_min=t0, time_max=t1, star_name="", conflict_group=""))
    pd.DataFrame(rows).to_csv(DATA / "weighted_observations.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(qualities).to_csv(DATA / "date_quality.csv", index=False, encoding="utf-8-sig")
    return pd.DataFrame(qualities), pd.DataFrame(rows)


def harmonic_fit(t, y, w, period):
    """Fit a weighted constant plus one harmonic and return its RMS."""
    a = 2 * np.pi * t / period
    X = np.c_[np.ones(len(t)), np.cos(a), np.sin(a)]
    coef = np.linalg.lstsq(X * np.sqrt(w[:, None]), y * np.sqrt(w), rcond=None)[0]
    residual = y - X @ coef
    return float(np.sqrt(np.average(residual * residual, weights=w)))


def period_scan(quality, records, mode):
    """Compare all-date weighted fitting with the strict direct-date subset."""
    daily = records.groupby("date_label").agg(dec=("dec_candidate", "median"), diagnostic=("diagnostic", "max")).reset_index()
    direct = set(read("daily_prior_candidates").query("review == 'time_standard_unverified'")["date_label"])
    if mode == "direct":
        daily = daily[daily.date_label.isin(direct)].copy()
        daily["weight"] = 1.0
    elif mode == "weighted":
        daily = daily.merge(quality[["date_label", "base_weight"]], on="date_label", how="left")
        daily["weight"] = daily.base_weight
    elif mode == "noisy":
        daily = daily.merge(quality[["date_label", "quality_level"]], on="date_label", how="left")
        daily["weight"] = daily.quality_level.map({"A": 1.0, "B": 1.0, "C": 1.0, "D": 1.0, "E": 1.0})
    elif mode == "weighted_noE":
        daily = daily.merge(quality[["date_label", "base_weight", "quality_level"]], on="date_label", how="left")
        daily = daily[daily.quality_level != "E"].copy()
        daily["weight"] = daily.base_weight
    elif mode == "equal_all":
        daily = daily.merge(quality[["date_label"]], on="date_label", how="inner")
        daily["weight"] = 1.0
    daily = daily.dropna(subset=["dec"]).sort_values("date_label")
    t = (pd.to_datetime(daily.date_label) - pd.Timestamp("1582-01-01")).dt.days.to_numpy(float)
    y = daily.dec.to_numpy(float)
    w = daily.weight.to_numpy(float)
    cut = max(3, round(len(t) * 0.8))
    periods = np.linspace(180.0, 1200.0, 4096)
    errors = np.array([harmonic_fit(t[:cut], y[:cut], w[:cut], p) for p in periods])
    picks = np.argsort(errors)[:5]
    rows = []
    for rank, idx in enumerate(picks, 1):
        p = periods[idx]
        rows.append(dict(mode=mode, n_dates=len(t), n_train=cut, n_test=len(t)-cut,
                         rank=rank, period_days=p, train_weighted_rms_deg=errors[idx],
                         holdout_weighted_rms_deg=harmonic_fit(t[cut:], y[cut:], w[cut:], p),
                         first_test_day=daily.date_label.iloc[cut]))
    return rows


if __name__ == "__main__":
    quality, long_table = build_tables()
    records = read("mars_records")
    result = period_scan(quality, records, "direct")
    result += period_scan(quality, records, "weighted")
    result += period_scan(quality, records, "noisy")
    result += period_scan(quality, records, "weighted_noE")
    result += period_scan(quality, records, "equal_all")
    pd.DataFrame(result).to_csv(OUT / "weighted_periods.csv", index=False, encoding="utf-8-sig")
    counts = quality.groupby("quality_level").size().to_dict()
    (OUT / "manifest.json").write_text(json.dumps({"date_count": len(quality), "long_rows": len(long_table),
        "quality_counts": counts, "periods": [180, 1200], "date_split": 0.8}, indent=2), encoding="utf-8")
    print(json.dumps({"dates": len(quality), "long_rows": len(long_table), "quality_counts": counts}, ensure_ascii=False))
