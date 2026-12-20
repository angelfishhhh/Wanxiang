"""Optional report plots. This module is never imported by the blind driver."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from evaluate import OUT, ROOT, windows
import baseline
import solution


def main():
    cases = pd.read_csv(OUT / "q3_cases.csv")
    cases["delta"] = cases.M1 - cases.B1
    print(cases.groupby(cases.agreement >= 0.5).agg(
        days=("site", "size"), C0=("C0", "mean"), M0=("M0", "mean"), M1=("M1", "mean")))
    data = pd.read_csv(ROOT / "train.csv", parse_dates=["time"])
    fig, axes = plt.subplots(1, 2, figsize=(9, 2.95), layout="constrained")
    rows = []
    # Same validation date, opposite results at two stations.
    for models, base, site, hist, f, truth in windows(data, True):
        date = f.time.iloc[0].date()
        if site not in ("A", "B") or str(date) != "2025-12-31":
            continue
        ax = axes["AB".index(site)]
        x = f.nwp_ghi.to_numpy()/1000
        b1 = baseline.predict(base, hist, f)
        pred = solution.predict(models, hist, f)
        slope, shift, agreement = solution.estimate(models[site], hist, f)
        posthoc = np.dot(x, truth / f.capacity_mw.to_numpy()) / np.dot(x, x)
        rows.append(dict(site=site, date=date, reference=base[site], analog=slope,
                         corrected=slope+shift*agreement*solution.GAIN, observed_slope=posthoc,
                         peak_mw=truth.max(), baseline_peak_mw=b1.max(), model_peak_mw=pred.max()))
        hours = np.arange(96)/4
        ax.plot(hours, truth, color="#142e44", lw=2, label="Observed")
        ax.plot(hours, b1, color="#d27a29", ls="--", label="B1")
        ax.plot(hours, pred, color="#008479", label="M1")
        ax.set_title(f"Site {site}   /   31 Dec", loc="left", fontsize=10, color="#142e44")
        ax.set_xticks([0, 6, 12, 18, 24], ["00", "06", "12", "18", "24"])
        ax.set(xlim=(0, 24), ylim=(0, None), ylabel="Power (MW)")
        ax.grid(axis="y", color="#e2e8ec", lw=0.8)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(length=0, pad=5, colors="#37526a")
        ax.legend(frameon=False, loc="upper left", fontsize=8)
    fig.savefig(OUT / "q3_examples.png", dpi=200)
    plt.close(fig)
    pd.DataFrame(rows).to_csv(OUT / "q3_examples.csv", index=False, float_format="%.8f")


if __name__ == "__main__":
    main()
