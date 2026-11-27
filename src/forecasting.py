"""Step 4: the forecasting methods.

Convention used everywhere: F[i, t] is the forecast made for product i at the START
of week t, so it may only use weeks 0 ... t-1.  Tests in checks.py verify this.
"""
import itertools

import numpy as np
from sklearn.ensemble import RandomForestRegressor

import config

METHODS = ["Zero", "Naive", "Moving average", "SES", "Croston", "SBA", "TSB", "Random forest"]


# ---------------------------------------------------------------- simple methods
def zero(D, first):
    return np.zeros_like(D)


def naive(D, first):
    F = np.full_like(D, np.nan)
    F[:, 1:] = D[:, :-1]
    for i, start in enumerate(first):
        F[i, :start + 1] = np.nan
    return F


def moving_average(D, first, window):
    F = np.full_like(D, np.nan)
    for i, start in enumerate(first):
        total = np.concatenate([[0.0], np.cumsum(D[i, start:])])
        for t in range(start + 1, D.shape[1]):
            seen = t - start
            used = min(window, seen)
            F[i, t] = (total[seen] - total[seen - used]) / used
    return F


def _start_values(D, first):
    """Starting values from each product's first INIT_WEEKS weeks."""
    k = config.INIT_WEEKS
    block = np.array([D[i, s:s + k] if s + k <= D.shape[1] else np.pad(D[i, s:], (0, s + k - D.shape[1]))
                      for i, s in enumerate(first)])
    count = (block > 0).sum(axis=1)
    safe = np.maximum(count, 1)
    return {"level": block.mean(axis=1),
            "size": np.where(count > 0, block.sum(axis=1) / safe, 1.0),
            "interval": k / safe,
            "prob": safe / k,
            "ready": first + k}


def ses(D, first, alpha):
    F = np.full_like(D, np.nan)
    s = _start_values(D, first)
    level = s["level"].copy()
    for t in range(D.shape[1]):
        live = t >= s["ready"]
        F[live, t] = level[live]                                  # forecast first ...
        level = np.where(live, level + alpha * (D[:, t] - level), level)   # ... then learn
    return F


def croston(D, first, alpha):
    F = np.full_like(D, np.nan)
    s = _start_values(D, first)
    size, interval = s["size"].copy(), s["interval"].copy()
    gap = np.ones(D.shape[0])
    # weeks since the last sale at the moment the method starts
    for i, start in enumerate(first):
        block = D[i, start:start + config.INIT_WEEKS]
        sold = np.nonzero(block > 0)[0]
        gap[i] = len(block) - sold[-1] if len(sold) else len(block) + 1
    for t in range(D.shape[1]):
        live = t >= s["ready"]
        F[live, t] = size[live] / interval[live]
        sale = live & (D[:, t] > 0)
        size = np.where(sale, size + alpha * (D[:, t] - size), size)
        interval = np.where(sale, interval + alpha * (gap - interval), interval)
        gap = np.where(sale, 1.0, np.where(live, gap + 1, gap))
    return F


def sba(D, first, alpha):
    return (1 - alpha / 2) * croston(D, first, alpha)


def tsb(D, first, alpha, beta):
    """Teunter-Syntetos-Babai: sale probability updates every week, size only after a sale."""
    F = np.full_like(D, np.nan)
    s = _start_values(D, first)
    size, prob = s["size"].copy(), s["prob"].copy()
    for t in range(D.shape[1]):
        live = t >= s["ready"]
        F[live, t] = prob[live] * size[live]
        sale = live & (D[:, t] > 0)
        prob = np.where(live, prob + beta * ((D[:, t] > 0) - prob), prob)
        size = np.where(sale, size + alpha * (D[:, t] - size), size)
    return F


def candidates(name):
    """All parameter settings to try on validation weeks."""
    grid = config.SMOOTHING_GRID
    if name == "Zero":
        return [({}, zero)]
    if name == "Naive":
        return [({}, naive)]
    if name == "Moving average":
        return [({"window": w}, moving_average) for w in config.MOVING_AVERAGE_WINDOWS]
    if name == "TSB":
        return [({"alpha": a, "beta": b}, tsb) for a, b in itertools.product(grid, grid)]
    function = {"SES": ses, "Croston": croston, "SBA": sba}[name]
    return [({"alpha": a}, function) for a in grid]


# ---------------------------------------------------------------- random forest
class ForestData:
    """Features for every (product, week). Everything uses past weeks only,
    apart from calendar fields, which are known in advance."""

    def __init__(self, D, price, first, weeks):
        n, T = D.shape
        self.D, self.first, self.T = D, first, T
        X = np.full((n, T, 22), np.nan, dtype=np.float32)
        self.scale = np.ones((n, T))
        week_no = weeks.isocalendar().week.to_numpy(float)
        month = weeks.month.to_numpy(float)
        christmas = np.array([(np.datetime64(f"{d.year}-12-25") - np.datetime64(d.date()))
                              / np.timedelta64(7, "D") for d in weeks])
        christmas = np.where(christmas < 0, christmas + 52, christmas)
        for i in range(n):
            start = first[i]
            seen_prices = []
            for t in range(start + 1, T):
                if not np.isnan(price[i, t - 1]):
                    seen_prices.append(price[i, t - 1])
                past = D[i, start:t]
                scale = max(past.mean(), 1.0)
                self.scale[i, t] = scale
                lags = [past[-k] / scale if len(past) >= k else np.nan for k in (1, 2, 3, 4, 5, 6, 7, 8, 13)]
                means = [past[-w:].mean() / scale for w in (4, 8, 13, 26)]
                sold = np.nonzero(past > 0)[0]
                since = len(past) - sold[-1] if len(sold) else len(past) + 1
                zero_share = (past[-13:] == 0).mean()
                nonzero = past[past > 0]
                size_cv = nonzero.std() / nonzero.mean() if len(nonzero) else 0
                relative_price = seen_prices[-1] / np.mean(seen_prices) if seen_prices else 1.0
                X[i, t, :21] = lags + means + [since, zero_share, (past > 0).mean(), size_cv,
                                          np.log1p(scale), relative_price,
                                          week_no[t], month[t]]
        X[:, :, 21] = christmas[None, :]
        self.X = np.nan_to_num(X, nan=-1.0)

    def training_rows(self, fit_week, horizon):
        """Only rows whose whole target period ended before fit_week."""
        rows, weeks = [], []
        for i, start in enumerate(self.first):
            for t in range(start + config.INIT_WEEKS, fit_week - horizon + 1):
                rows.append(i)
                weeks.append(t)
        return np.array(rows), np.array(weeks)

    def forecast(self, horizon, params, start, end):
        """Rolling forecasts of the TOTAL demand in weeks t ... t+horizon-1, for start <= t < end."""
        F = np.full((self.D.shape[0], self.T), np.nan)
        cumulative = np.concatenate([np.zeros((self.D.shape[0], 1)), np.cumsum(self.D, axis=1)], axis=1)
        for fit_week in range(start, end, config.RF_REFIT_EVERY):
            i, t = self.training_rows(fit_week, horizon)
            target = (cumulative[i, t + horizon] - cumulative[i, t]) / self.scale[i, t]
            model = RandomForestRegressor(n_estimators=config.RF_TREES, random_state=config.SEED,
                                          n_jobs=-1, **params)
            model.fit(self.X[i, t], target)
            block = np.arange(fit_week, min(fit_week + config.RF_REFIT_EVERY, end))
            features = self.X[:, block].reshape(-1, self.X.shape[2])
            prediction = model.predict(features).reshape(self.D.shape[0], len(block))
            F[:, block] = np.maximum(prediction, 0) * self.scale[:, block]
        self.last_model = model
        return F


FEATURE_NAMES = ([f"lag {k}" for k in (1, 2, 3, 4, 5, 6, 7, 8, 13)]
                 + [f"mean of last {w} weeks" for w in (4, 8, 13, 26)]
                 + ["weeks since last sale", "share of zero weeks (last 13)", "share of weeks with sales",
                    "variation in sale size", "average demand level", "last price vs usual price",
                    "week of year", "month", "weeks to Christmas"])
