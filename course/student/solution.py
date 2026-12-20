"""Offline day-ahead PV forecast. All features are available at midnight."""
import numpy as np

SLOTS = 96
NEIGHBORS = 24
GAIN = 0.10
PREVIOUS_WEIGHT = 1.0


def _matrix(column):
    return column.to_numpy(dtype=float).reshape(-1, SLOTS)


def _features(x, temp):
    """Daily forecast descriptors on fixed, interpretable distance scales."""
    length = (x > 0).sum(axis=1)
    energy = x.sum(axis=1)
    roughness = np.abs(np.diff(x, n=2, axis=1)).sum(axis=1) / (energy + 1e-6)
    return np.column_stack((
        energy / np.maximum(length, 1) / 0.08,
        x.max(axis=1) / 0.15,
        roughness / 0.035,
        length / 8,
        temp.mean(axis=1) / 15,
    ))


def _days(frame):
    x = _matrix(frame.nwp_ghi) / 1000.0
    y = _matrix(frame.power_mw) / _matrix(frame.capacity_mw)
    mass = (x * x).sum(axis=1)
    beta = (x * y).sum(axis=1) / (mass + 1e-8)
    return x, y, mass, beta, _features(x, _matrix(frame.nwp_temp))


def _previous(frame, x):
    """Day-length adjusted mean irradiance, only used with a one-day lag."""
    length = np.maximum((x > 0).sum(axis=1), 1)
    return _matrix(frame.lmd_ghi).sum(axis=1) / (100 * length) * (48 / length)


def fit(train):
    """Each station owns a reference slope and a bank of complete training days."""
    models = {}
    for site, group in train.groupby("site"):
        group = group.sort_values("time")
        day = group.time.dt.normalize()
        full = group[day.groupby(day).transform("size") == SLOTS]
        x, y, mass, beta, features = _days(full)
        base = (x * y).sum() / (mass.sum() + 1.0)
        # Exclude day one and gaps so the lag is always exactly one day.
        dates = full.time.iloc[::SLOTS].to_numpy()
        valid = (mass[1:] > 0.05) & (np.diff(dates) == np.timedelta64(1, "D"))
        pairs = np.column_stack((features[1:], _previous(full, x)[:-1]))
        models[site] = (base, pairs[valid], beta[1:][valid])
    return models


def _similar(model, query, k, weight):
    base, features, slopes = model
    if not len(slopes):
        return np.full(len(query), base)
    diff = query[:, None] - features
    diff[:, :, -1] *= weight
    distances = (diff ** 2).sum(axis=2)
    nearest = distances.argsort(axis=1, kind="stable")[:, :k]
    # Robust to cloudy days with very small irradiance denominators.
    return np.median(slopes[nearest], axis=1)


def estimate(model, history, forecast, k=NEIGHBORS, weight=PREVIOUS_WEIGHT):
    """Return the conditional slope and a bounded, per-case history correction."""
    x = _matrix(forecast.nwp_ghi) / 1000.0
    target = _features(x, _matrix(forecast.nwp_temp))
    hx, _, mass, beta, features = _days(history)
    # Seven past days yield six complete transitions and the forecast query.
    query = np.column_stack((np.vstack([features[1:], target]), _previous(history, hx)))
    slopes = _similar(model, query, k, weight)
    residual = np.where(mass[1:] > 0.05, np.clip(beta[1:] - slopes[:-1], -0.3, 0.3), 0)
    weights = 0.7 ** np.arange(len(residual) - 1, -1, -1)
    shift = np.average(residual, weights=weights)
    agreement = abs(shift) / (np.average(abs(residual), weights=weights) + 1e-8)
    return slopes[-1], shift, agreement


def power(forecast, slope):
    ratio = np.clip(slope * forecast.nwp_ghi.to_numpy() / 1000.0, 0, 1)
    return ratio * forecast.capacity_mw.to_numpy()


def predict(models, history, forecast):
    """No fitted parameters or cross-case state are modified here."""
    model = models[forecast.site.iloc[0]]
    slope, shift, agreement = estimate(model, history, forecast)
    return power(forecast, slope + GAIN * agreement * shift)
