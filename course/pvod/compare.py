"""Run the three-way experiment with the upstream rolling protocol."""
import sys
from pathlib import Path

from mlforecast.auto import AutoRandomForest
from eneygyexpert.data import ForecastData
from eneygyexpert.pipeline import train_validation_test
from eneygyexpert.rolling_models import create_model
from eneygyexpert.rolling_models.report import save_pipeline_result

PACKAGE = Path(__file__).resolve().parents[2] / "packages" / "energy-expert"
sys.path.insert(0, str(PACKAGE / "examples"))
from pvod_split_pipeline import load_station


def forest_space(trial):
    # Bound the CPU cost of refitting at every inner origin. No test data here.
    return {
        "n_estimators": 32,
        "max_depth": trial.suggest_int("max_depth", 3, 8),
        "min_samples_leaf": trial.suggest_int("min_samples_leaf", 4, 24),
        "max_features": 1.0,
        "random_state": 42,
        "n_jobs": 1,
    }


def main():
    frame = load_station(PACKAGE / "dataset/PVOD/station00.csv")
    frame["unique_id"] = "PVOD"
    observed = tuple(c for c in frame if c.startswith("lmd_"))
    nwp = tuple(c for c in frame if c.startswith("nwp_"))
    data = ForecastData(
        frame, "15min", historical_covariate_cols=observed + nwp,
        future_covariate_cols=nwp,
        future_covariates=frame[["unique_id", "ds", *nwp]],
    )
    settings = dict(h=96, season_length=96, context_length=672, num_samples=3)
    naive = create_model("SeasonalNaive", h=96, season_length=96)
    ridge = create_model("AutoRidge", **settings)
    forest = create_model("AutoRandomForest", **settings)
    forest.auto_model = AutoRandomForest(config=forest_space)
    result = train_validation_test(
        data, [naive, ridge, forest], h=96, step_size=96, seasonality=96,
        top_k=3, metric="mae",
    )
    save_pipeline_result(result, PACKAGE / "outputs/q2")
    print(result.leaderboard.to_string(index=False))
    for name in result.selected_models:
        print(result.test_results[name].summary.to_string(index=False))


if __name__ == "__main__":
    main()
