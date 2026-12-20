"""Regression, immutability, and blind-input checks using only the student package."""
import hashlib
import pickle
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

import run
import solution
from evaluate import ROOT, INPUTS, OUT, windows

DRIVER_HASH = "707fcc7cef9b00340715a107bdee42982b26ab0ae95f6ff0ac5e788cb762108d"


def main():
    assert hashlib.sha256((ROOT / "run.py").read_bytes()).hexdigest() == DRIVER_HASH
    data = run.load(ROOT / "train.csv")
    cases = list(windows(data, True))
    assert len(cases) == 12
    model = cases[0][0]
    before = pickle.dumps(model)
    scores = []
    inputs = []
    for i, (_, _, site, history, forecast, truth) in enumerate(cases):
        assert list(forecast) == INPUTS
        assert len(history) == 672 and len(forecast) == 96
        assert history.site.eq(site).all() and forecast.site.eq(site).all()
        pred = solution.predict(model, history, forecast)
        assert pred.shape == (96,) and np.isfinite(pred).all()
        assert ((pred >= 0) & (pred <= forecast.capacity_mw.to_numpy())).all()
        scores.append(100 * np.mean(abs(pred - truth) / forecast.capacity_mw.to_numpy()))
        inputs.append((f"demo{i:02d}", history, forecast))
    assert before == pickle.dumps(model)
    reference = pd.read_csv(OUT / "q3_cases.csv")
    np.testing.assert_allclose(reference.M1, scores, atol=1e-7)
    train = data[data.time < "2025-11-30"]
    forward = run.replay(train, inputs)
    reverse = run.replay(train, inputs[::-1])
    pd.testing.assert_frame_equal(forward.sort_values(["case_id", "time"]).reset_index(drop=True),
                                  reverse.sort_values(["case_id", "time"]).reset_index(drop=True))

    # Test the file-based interface on a mock pack, without any teacher labels.
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        train.to_csv(tmp / "train.csv", index=False)
        for idx, name in [(1, "history"), (2, "forecast")]:
            frame = pd.concat([case[idx].assign(case_id=case[0]) for case in inputs])
            frame.to_csv(tmp / f"{name}.csv", index=False)
        subprocess.run([sys.executable, "-B", str(ROOT / "run.py"), ".", "result.csv"],
                       cwd=tmp, check=True)
        observed = run.load(tmp / "result.csv")
        pd.testing.assert_frame_equal(observed, forward, atol=1e-9, rtol=1e-9)
    print(f"PASS: {len(forward)} points, unchanged model, order invariance, offline CLI.")
    print(f"Mean nMAE = {np.mean(scores):.6f}%")


if __name__ == "__main__":
    main()
