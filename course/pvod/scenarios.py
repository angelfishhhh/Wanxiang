"""Separate weather strata with a train-only threshold, then inspect one failure."""
import sys

import numpy as np
import pandas as pd

from reproduce import MODELS, OUT, PKG, draw_power, plt, read_results, style

sys.path.insert(0, str(PKG / "examples"))
from pvod_split_pipeline import load_station

NAMES = MODELS + ["AutoRandomForest"]


def split_level(train, start):
    # Non-overlapping whole days beginning at the same clock time as the test.
    starts = np.flatnonzero(train.ds.dt.time == start.time())
    ghi = train.nwp_globalirrad.to_numpy()
    means = [ghi[i:i+96].mean() for i in starts if i + 96 <= len(ghi)]
    if not means or not np.isfinite(means).all():
        raise ValueError("Need complete training forecasts")
    return float(np.median(means)), len(means)


def compare_scenarios(x):
    rows = []
    for group, frame in [("all", x), *x.groupby("level")]:
        for name in NAMES:
            error = frame[name] - frame.y
            rows.append(dict(level=group, model=name, windows=frame.origin.nunique(),
                             points=len(frame), mae=error.abs().mean(),
                             rmse=np.sqrt((error ** 2).mean()), bias=error.mean()))
    return pd.DataFrame(rows)


def main():
    x, meta = read_results("q2", NAMES)
    original, first_meta = read_results("q1", MODELS)
    assert meta["boundaries"] == first_meta["boundaries"]
    pd.testing.assert_frame_equal(original, x[original.columns], atol=1e-8, rtol=1e-8)
    source = load_station(PKG / "dataset/PVOD/station00.csv")
    train = source[source.ds <= pd.Timestamp(meta["boundaries"]["train_end"])]
    threshold, count = split_level(train, x.ds.min())
    weather = source[["ds", "nwp_globalirrad", "lmd_totalirrad"]]
    x = x.merge(weather, on="ds", how="left", validate="1:1")
    if x.isna().any().any():
        raise ValueError("Weather and forecasts are not aligned")
    windows = x.groupby("origin").nwp_globalirrad.mean().to_frame("mean_nwp")
    windows["threshold"] = threshold
    windows["level"] = np.where(windows.mean_nwp < threshold, "low", "high")
    if windows.level.nunique() != 2:
        raise ValueError("The training threshold does not separate the test cases")
    x["level"] = x.origin.map(windows.level)
    errors = x[NAMES].sub(x.y, axis=0).abs()
    # This post-hoc diagnostic must not be used as a forecasting input.
    by_zero = errors.groupby(x.y.eq(0).rename("zero_power")).mean()
    by_zero["points"] = x.y.eq(0).value_counts()
    by_zero.to_csv(OUT / "q2_zero_power.csv", float_format="%.8f")
    windows[NAMES] = errors.groupby(x.origin).mean()
    windows["mean_mae"] = windows[NAMES].mean(axis=1)
    worst = windows.mean_mae.idxmax()
    sample = x[x.origin == worst]
    summary = compare_scenarios(x)
    print(f"Train windows: {count}, median = {threshold:.4f}")
    print(summary.to_string(index=False))
    print(windows.loc[worst])
    print(sample.loc[errors.loc[sample.index].mean(axis=1).idxmax()])
    windows.to_csv(OUT / "q2_windows.csv", float_format="%.8f")
    summary.to_csv(OUT / "q2_scenarios.csv", index=False, float_format="%.8f")
    sample.to_csv(OUT / "q2_case.csv", index=False, float_format="%.8f")
    fig, (power, solar) = plt.subplots(2, 1, figsize=(9, 5.4), layout="constrained")
    draw_power(power, sample, NAMES)
    solar.plot(sample.ds, sample.nwp_globalirrad, color="#306bb2", ls="--", label="GHI forecast")
    solar.plot(sample.ds, sample.lmd_totalirrad, color="#b04c35", label="GHI observed")
    style(solar, "Irradiance (source units)")
    fig.savefig(OUT / "q2_case.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
