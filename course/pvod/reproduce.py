"""Invoke the unmodified course example, then audit the two-model outputs."""
import json
import os
from pathlib import Path
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as dates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COURSE = Path(__file__).resolve().parents[1]
PKG = COURSE.parent / "packages/energy-expert"
OUT = COURSE / "results"
COLORS = {"Observed": "#142e44", "SeasonalNaive": "#d27a29",
          "AutoRidge": "#008479", "AutoRandomForest": "#7552af"}
MODELS = ["SeasonalNaive", "AutoRidge"]


def run():
    command = [
        sys.executable, "examples/pvod_models_pipeline.py", "dataset/PVOD/station00.csv",
        "--models", *MODELS, "--h", "96", "--step", "96", "--season-length", "96",
        "--context", "672", "--num-samples", "3", "--top-k", "2",
        "--plot", "--plot-seed", "42", "--output", "outputs/q1",
    ]
    subprocess.run(command, cwd=PKG, check=True,
                   env=dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1"))


def read_results(question, names):
    raw = PKG / "outputs" / question
    meta = json.loads((raw / "selection.json").read_text(encoding="utf-8"))
    if set(meta["selected_models"]) != set(names):
        raise ValueError("Missing test models. Check top_k.")
    val = pd.read_csv(raw / "validation_scores.csv").sort_values(["mae", "model"])
    scores = pd.read_csv(raw / "test_comparison_scores.csv")
    val["rank"] = np.arange(1, len(val) + 1)
    board = val[["rank", "model", "mae", "rmse"]].merge(
        scores[["model", "n_origins", "n_predictions", "mae", "rmse"]],
        on="model", validate="1:1", suffixes=("_valid", "_test"))
    f = pd.read_csv(raw / "test_comparison_forecasts.csv", parse_dates=["origin", "ds"])
    keys = ["unique_id", "origin", "lead", "ds"]
    table = None
    for name in names:
        x = f.loc[f.model == name].sort_values(keys).reset_index(drop=True)
        if table is None:
            table = x[keys + ["y"]].copy()
        pd.testing.assert_frame_equal(table[keys + ["y"]], x[keys + ["y"]])
        if x.duplicated(keys).any() or not np.isfinite(x.y_pred).all():
            raise ValueError("Invalid forecast series")
        table[name] = x.y_pred
        err = x.y_pred - x.y
        row = board.set_index("model").loc[name]
        np.testing.assert_allclose([err.abs().mean(), np.sqrt((err ** 2).mean())],
                                   [row.mae_test, row.rmse_test], atol=1e-9)
    if not table.groupby("origin").size().eq(96).all():
        raise ValueError("Partial window")
    if not (table.ds - table.origin).eq(pd.to_timedelta(table.lead * 15, unit="min")).all():
        raise ValueError("Timestamp/lead mismatch")
    OUT.mkdir(parents=True, exist_ok=True)
    board.to_csv(OUT / f"{question}_scores.csv", index=False, float_format="%.9f")
    return table, meta


def style(ax, label):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#c4ced6")
    ax.grid(axis="y", color="#e2e8ec", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylabel(label)
    ax.xaxis.set_major_formatter(dates.DateFormatter("%H:%M"))
    ax.xaxis.set_major_locator(dates.HourLocator(byhour=range(0, 24, 3)))
    ax.tick_params(length=0, pad=6, colors="#37526a")
    ax.margins(x=0)
    ax.legend(frameon=False, ncol=4, loc="lower left", bbox_to_anchor=(0, 1),
              fontsize=9, columnspacing=1.5)


def draw_power(ax, sample, names):
    ax.plot(sample.ds, sample.y, label="Observed", color=COLORS["Observed"], lw=2.1)
    for name, ls in zip(names, ["--", "-", "-."]):
        ax.plot(sample.ds, sample[name], ls, label=name, color=COLORS[name], lw=1.65)
    style(ax, "Power (source units)")


def summarize():
    frame, meta = read_results("q1", MODELS)
    sample = frame.loc[frame.origin == frame.origin.min()]
    sample.to_csv(OUT / "q1_first.csv", index=False, float_format="%.8f")
    print(meta["boundaries"], meta["inner_n_windows"])
    print(sample.ds.min(), sample.ds.max(), sample.y.max())
    print(sample[MODELS].sub(sample.y, axis=0).abs().mean())
    fig, ax = plt.subplots(figsize=(9, 3.25), layout="constrained")
    draw_power(ax, sample, MODELS)
    fig.savefig(OUT / "q1_first.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    if "--summarize-only" not in sys.argv:
        run()
    summarize()
