"""Chronological development and held-out checks separate from the fixed driver."""
import argparse
from pathlib import Path
from itertools import product

import numpy as np
import pandas as pd

import baseline
import solution as algo

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "results"
INPUTS = ["site", "time", "capacity_mw", "nwp_ghi", "nwp_temp"]
METHODS = ["B0", "B1", "C0", "M0", "M1"]


def windows(data, final):
    # Freeze the full December check at the same cutoff as run.py.
    if final:
        splits = [("2025-11-30", 4)]
    else:
        splits = [(f"2025-{month:02d}-01", 3) for month in (6, 9, 11)]
    for start, count in splits:
        start = pd.Timestamp(start)
        train = data[data.time < start]
        models = algo.fit(train)
        base = baseline.fit(train)
        for j in range(count):
            day = start + pd.Timedelta(days=8*j + 7)
            block = data[(data.time >= day - pd.Timedelta(days=7)) &
                         (data.time < day + pd.Timedelta(days=1))]
            for site, part in block.groupby("site"):
                assert len(part) == 768 and part.time.diff().dropna().eq(pd.Timedelta("15min")).all()
                hist, actual = part.iloc[:672], part.iloc[672:]
                assert train.time.max() < hist.time.min() < day == actual.time.min()
                yield models, base, site, hist, actual[INPUTS], actual.power_mw.to_numpy()


def nmae(pred, truth, capacity):
    assert pred.shape == (96,) and np.isfinite(pred).all()
    return 100 * np.mean(np.abs(pred - truth) / capacity)


def evaluate(data, final=False):
    rows = []
    sizes = [algo.NEIGHBORS] if final else [8, 12, 16, 24, 48]
    weights = [algo.PREVIOUS_WEIGHT] if final else [0, 0.5, 1, 2]
    gains = [algo.GAIN] if final else [0.10, 0.25, 0.50]
    for models, base, site, h, f, truth in windows(data, final):
        prev = h.power_mw.to_numpy()[-96:]
        original = baseline.predict(base, h, f)
        for k, weight in product(sizes, weights):
            slope, shift, agree = algo.estimate(models[site], h, f, k, weight)
            for gain in gains:
                preds = (prev, original, algo.power(f, slope),
                         algo.power(f, slope + gain * shift),
                         algo.power(f, slope + gain * agree * shift))
                if final:
                    np.testing.assert_allclose(preds[-1], algo.predict(models, h, f))
                row = dict(site=site, date=f.time.iloc[0].date(), k=k, weight=weight, gain=gain,
                           slope=slope, shift=shift, agreement=agree)
                for name, pred in zip(METHODS, preds):
                    row[name] = nmae(pred, truth, f.capacity_mw.to_numpy())
                rows.append(row)
    results = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True, parents=True)
    if not final:
        board = results.groupby(["k", "weight", "gain"])[METHODS].mean().sort_values("M1")
        chosen = results[(results.k == algo.NEIGHBORS) &
                         (results.weight == algo.PREVIOUS_WEIGHT) &
                         (results.gain == algo.GAIN)]
        chosen.to_csv(OUT / "q3_dev_cases.csv", index=False, float_format="%.8f")
        board.to_csv(OUT / "q3_dev.csv", float_format="%.8f")
    else:
        results.to_csv(OUT / "q3_cases.csv", index=False, float_format="%.8f")
        board = results.groupby("site")[METHODS].mean()
        board.loc["mean"] = board.mean()
        board.to_csv(OUT / "q3_sites.csv", float_format="%.8f")
    print(board.round(6).to_string())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--final", action="store_true", help="Use the December holdout")
    args = parser.parse_args()
    data = pd.read_csv(ROOT / "train.csv", parse_dates=["time"])
    if not args.final:
        data = data[data.time < "2025-11-30"]
    evaluate(data, args.final)
