"""Step 5: choose settings on validation weeks, then score the test weeks."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, wilcoxon

import config
from src import forecasting as fc

METRICS = ["MAE", "RMSE", "MASE", "RMSSE", "bias", "scaled_bias"]


def scales(actual, first, train_end):
    """Per product: in-sample error of the naive forecast on training weeks (used by MASE/RMSSE)."""
    absolute, squared = [], []
    for i, start in enumerate(first):
        change = np.diff(actual[i, start:train_end])
        absolute.append(max(np.abs(change).mean(), 1e-9))
        squared.append(max((change ** 2).mean(), 1e-9))
    return np.array(absolute), np.array(squared)


def product_metrics(F, actual, window, scale_abs, scale_sq):
    error = F[:, window] - actual[:, window]          # positive bias = forecast too high
    mae = np.abs(error).mean(axis=1)
    mse = (error ** 2).mean(axis=1)
    return pd.DataFrame({"MAE": mae, "RMSE": np.sqrt(mse), "MASE": mae / scale_abs,
                         "RMSSE": np.sqrt(mse / scale_sq), "bias": error.mean(axis=1),
                         "scaled_bias": error.mean(axis=1) / scale_abs})


class Experiment:
    """One test window with one cleaning version of the input data.

    D      = demand the methods learn from (depends on the cleaning version)
    actual = demand used for scoring (always version A, the same for every version)
    """

    def __init__(self, D, actual, price, first, classes, weeks, window, log, use_forest=True):
        self.D, self.actual, self.first, self.classes = D, actual, first, np.asarray(classes)
        self.weeks, self.log = weeks, log
        self.train_end, self.val_end, self.test_end = window
        self.val = np.arange(self.train_end, self.val_end)
        self.test = np.arange(self.val_end, self.test_end)
        self.pool_start = max(self.train_end - config.ERROR_HISTORY_WEEKS, int(first.max()) + config.INIT_WEEKS)
        self.scale_abs, self.scale_sq = scales(actual, first, self.train_end)
        self.methods = fc.METHODS if use_forest else fc.METHODS[:-1]
        self.params, self.F = [], {}
        self._tune_simple()
        if use_forest:
            self.forest = fc.ForestData(D, price, first, weeks)
            self._tune_forest()

    def _validation_score(self, F):
        """Mean squared scaled error per product on validation weeks (lower is better)."""
        return ((F[:, self.val] - self.actual[:, self.val]) ** 2).mean(axis=1) / self.scale_sq

    def _tune_simple(self):
        # One setting per method and demand class, picked on validation weeks only.
        for method in fc.METHODS[:-1]:
            options = fc.candidates(method)
            forecasts = [function(self.D, self.first, **p) for p, function in options]
            scores = np.array([self._validation_score(F) for F in forecasts])
            final = np.full_like(self.D, np.nan)
            for name in config.CLASSES:
                members = self.classes == name
                if not members.any():
                    continue
                best = int(scores[:, members].mean(axis=1).argmin())
                final[members] = forecasts[best][members]
                self.params.append({"method": method, "class": name,
                                    "settings": str(options[best][0] or "none")})
            self.F[method] = final

    def _tune_forest(self):
        results = []
        for params in config.RF_GRID:
            F = self.forest.forecast(1, params, self.train_end, self.val_end)
            results.append(np.mean(self._validation_score(F)))
        self.rf_params = config.RF_GRID[int(np.argmin(results))]
        self.params.append({"method": "Random forest", "class": "all (one pooled model)",
                            "settings": str(self.rf_params)})
        self.F["Random forest"] = self.forest.forecast(1, self.rf_params, self.pool_start, self.test_end)
        self.importance = pd.DataFrame({"feature": fc.FEATURE_NAMES,
                                        "importance": self.forest.last_model.feature_importances_}
                                       ).sort_values("importance", ascending=False)

    def horizon_forecasts(self, horizon):
        """Forecast of total demand over `horizon` weeks for every method."""
        out = {m: self.F[m] * horizon for m in fc.METHODS[:-1]}      # flat forecasts
        out["Random forest"] = self.forest.forecast(horizon, self.rf_params, self.pool_start, self.test_end)
        return out

    def accuracy(self, window):
        frames = []
        for method in self.methods:
            table = product_metrics(self.F[method], self.actual, window, self.scale_abs, self.scale_sq)
            assert not table[["MAE", "RMSE"]].isna().any().any(), f"missing forecast: {method}"
            table["method"], table["class"], table["row"] = method, self.classes, np.arange(len(table))
            frames.append(table)
        return pd.concat(frames, ignore_index=True)


def summarise(per_product):
    """Average metrics by class and over all products, plus ranks inside each class."""
    by_class = per_product.groupby(["class", "method"], as_index=False)[METRICS].mean()
    overall = per_product.groupby("method", as_index=False)[METRICS].mean()
    overall.insert(0, "class", "All products")
    table = pd.concat([by_class, overall], ignore_index=True)
    best = per_product.loc[per_product.groupby(["class", "row"])["RMSSE"].idxmin()]
    share = (best.groupby(["class", "method"]).size() / per_product.groupby("class").row.nunique()
             ).rename("share_of_products_best_RMSSE").reset_index()
    table = table.merge(share, on=["class", "method"], how="left")
    # Medians: a few products with very small training errors can dominate the averages.
    middle = per_product.groupby(["class", "method"], as_index=False)[["MASE", "RMSSE"]].median()
    middle_all = per_product.groupby("method", as_index=False)[["MASE", "RMSSE"]].median()
    middle_all.insert(0, "class", "All products")
    middle = pd.concat([middle, middle_all]).rename(columns={"MASE": "median_MASE", "RMSSE": "median_RMSSE"})
    table = table.merge(middle, on=["class", "method"], how="left")
    real = table.method != "Zero"          # the zero forecast is a warning check, not a candidate
    for metric in ["MAE", "RMSE", "MASE", "RMSSE"]:
        table[f"rank_{metric}"] = table[real].groupby("class")[metric].rank(method="min")
    order = {c: k for k, c in enumerate(config.CLASSES + ["All products"])}
    table["_c"] = table["class"].map(order)
    table["_m"] = table.method.map({m: k for k, m in enumerate(fc.METHODS)})
    return table.sort_values(["_c", "_m"]).drop(columns=["_c", "_m"]).reset_index(drop=True)


def significance(per_product):
    """Wilcoxon signed-rank test: is the best method (RMSSE) really better than each other one?"""
    rows = []
    groups = [(c, per_product[per_product["class"] == c]) for c in config.CLASSES]
    groups.append(("All products", per_product))
    for name, group in groups:
        if group.empty:
            continue
        wide = group.pivot(index="row", columns="method", values="RMSSE").drop(columns="Zero")
        best = wide.mean().idxmin()
        results = []
        for other in wide.columns.drop(best):
            difference = wide[other] - wide[best]
            p = wilcoxon(difference).pvalue if np.any(difference != 0) else 1.0
            results.append((other, difference.mean(), difference.median(), p))
        results.sort(key=lambda r: r[3])
        running = 0.0
        for k, (other, mean_diff, median_diff, p) in enumerate(results):   # Holm correction
            running = max(running, min(1.0, p * (len(results) - k)))
            rows.append({"class": name, "best_method": best, "compared_with": other,
                         "mean_RMSSE_difference": mean_diff, "median_RMSSE_difference": median_diff,
                         "p_value": p, "p_value_holm": running,
                         "clear_difference_at_5pct": bool(running < 0.05 and median_diff > 0)})
    return pd.DataFrame(rows)


def validation_vs_test(validation, test):
    rows = []
    for metric in ["RMSSE", "MASE"]:
        for name in config.CLASSES + ["All products"]:
            v = validation[(validation["class"] == name) & (validation.method != "Zero")].set_index("method")[metric]
            t = test[(test["class"] == name) & (test.method != "Zero")].set_index("method")[metric]
            if v.empty:
                continue
            chosen = v.idxmin()
            rows.append({"metric": metric, "class": name, "best_on_validation": chosen,
                         "best_on_test": t.idxmin(),
                         "test_rank_of_validation_choice": int(t.rank(method="min")[chosen]),
                         "extra_error_vs_test_best_pct": 100 * (t[chosen] / t.min() - 1),
                         "rank_correlation_validation_test": spearmanr(v, t.loc[v.index])[0]})
    return pd.DataFrame(rows)
