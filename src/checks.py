"""Automatic self-tests. The run stops with an error if any of them fails."""
import numpy as np

import config
from src import forecasting as fc
from src import inventory
from src.demand import classify


def _reference(history, method, alpha, beta=None):
    """A plain one-product, one-loop version of SES / Croston / TSB, written separately."""
    k = config.INIT_WEEKS
    start = history[:k]
    sizes = [x for x in start if x > 0]
    level = sum(start) / k
    size = sum(sizes) / len(sizes) if sizes else 1.0
    interval, probability = k / max(len(sizes), 1), max(len(sizes), 1) / k
    gap = 1
    if sizes:
        last = max(i for i, x in enumerate(start) if x > 0)
        gap = k - last
    else:
        gap = k + 1
    out = [np.nan] * len(history)
    for t in range(k, len(history)):
        if method == "SES":
            out[t] = level
            level += alpha * (history[t] - level)
        elif method == "Croston":
            out[t] = size / interval
            if history[t] > 0:
                size += alpha * (history[t] - size)
                interval += alpha * (gap - interval)
                gap = 1
            else:
                gap += 1
        else:
            out[t] = probability * size
            probability += beta * ((1 if history[t] > 0 else 0) - probability)
            if history[t] > 0:
                size += alpha * (history[t] - size)
    return np.array(out)


def check_formulas(experiment, log):
    D, first = experiment.D, experiment.first
    for i in range(0, len(D), max(1, len(D) // 25)):
        s = first[i]
        history = D[i, s:]
        pairs = [("SES", fc.ses(D, first, 0.2)[i, s:], _reference(history, "SES", 0.2)),
                 ("Croston", fc.croston(D, first, 0.2)[i, s:], _reference(history, "Croston", 0.2)),
                 ("TSB", fc.tsb(D, first, 0.2, 0.1)[i, s:], _reference(history, "TSB", 0.2, 0.1))]
        for name, fast, slow in pairs:
            assert np.allclose(fast, slow, equal_nan=True), f"{name} formula check failed"
        t = D.shape[1] - 1
        assert np.isclose(fc.naive(D, first)[i, t], D[i, t - 1])
        assert np.isclose(fc.moving_average(D, first, 4)[i, t], D[i, t - 4:t].mean())
    log("  PASS  SES, Croston, TSB, naive and moving average match separate reference code")


def check_no_future_information(experiment, price, log):
    """Change everything from week k onwards. Forecasts made at or before week k must not change."""
    D, first = experiment.D, experiment.first
    rng = np.random.default_rng(1)
    k = experiment.val_end
    changed, changed_price = D.copy(), price.copy()
    changed[:, k:] = rng.integers(0, 10000, size=changed[:, k:].shape)
    changed_price[:, k:] = rng.uniform(1, 100, size=changed_price[:, k:].shape)
    for name in fc.METHODS[:-1]:
        for params, function in fc.candidates(name)[:3]:
            before = function(D, first, **params)[:, :k + 1]
            after = function(changed, first, **params)[:, :k + 1]
            assert np.allclose(before, after, equal_nan=True), f"{name} uses future data"
    other = fc.ForestData(changed, changed_price, first, experiment.weeks)
    assert np.allclose(experiment.forest.X[:, :k + 1], other.X[:, :k + 1]), "features use future data"
    for horizon in (1, 3):
        a = experiment.forest.forecast(horizon, experiment.rf_params, k, k + 1)[:, k]
        b = other.forecast(horizon, experiment.rf_params, k, k + 1)[:, k]
        assert np.allclose(a, b), "random forest uses future data"
    before = classify(D, first, experiment.train_end)
    after = classify(changed, first, experiment.train_end)
    assert before.equals(after), "demand classes use data after training"
    log("  PASS  no forecast, feature or demand class changes when future data is changed")


def check_simulation(experiment, log):
    F = experiment.F["SES"] * 3
    lead = 2
    result, rec = inventory.simulate(F, experiment.actual, lead, 0.95, "normal", experiment.pool_start,
                                     experiment.train_end, experiment.val_end, experiment.test_end)
    window = slice(experiment.train_end, experiment.test_end)
    ending = rec["start_stock"] + rec["received"][:, window].sum(1) - rec["filled"][:, window].sum(1)
    assert np.allclose(ending, rec["end_stock"][:, experiment.test_end - 1]), "stock does not balance"
    assert (rec["filled"] <= rec["demand"] + 1e-9).all() and (rec["end_stock"] >= -1e-9).all()
    assert np.allclose(result.demand, result.filled + result.units_short)
    weeks = np.arange(experiment.train_end + lead, experiment.test_end)
    assert np.allclose(rec["received"][:, weeks], rec["ordered"][:, weeks - lead]), "lead time wrong"
    log("  PASS  stock balances, demand = filled + short, orders arrive after the lead time")


def run_all(experiment, price, log):
    check_formulas(experiment, log)
    check_no_future_information(experiment, price, log)
    check_simulation(experiment, log)
