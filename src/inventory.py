"""Step 6: weekly order-up-to stock simulation (Gap 2) and safety stock rules (Gap 4).

Order of events in week t:
  1. orders due this week arrive
  2. review: order up to  S = forecast(lead time + 1 weeks) + safety stock
     the order arrives at the start of week t + lead time
  3. demand happens; anything not in stock is LOST (assumption)
"""
import numpy as np
import pandas as pd
from scipy.stats import norm, spearmanr

import config
from src import forecasting as fc

RULES = ["normal", "empirical"]


def horizon_total(actual, horizon):
    out = np.full_like(actual, np.nan)
    for t in range(actual.shape[1] - horizon + 1):
        out[:, t] = actual[:, t:t + horizon].sum(axis=1)
    return out


def safety_stock(F, totals, t, horizon, pool_start, target, rule):
    """Uses only errors whose whole period ended before week t."""
    past = slice(pool_start, t - horizon + 1)
    errors = totals[:, past] - F[:, past]         # positive = demand higher than forecast
    assert errors.shape[1] >= 8 and not np.isnan(errors).any()
    if rule == "normal":
        return norm.ppf(target) * errors.std(axis=1, ddof=1)
    return np.quantile(errors, target, axis=1)


def simulate(F, actual, lead, target, rule, pool_start, warmup_start, test_start, test_end):
    horizon = lead + 1
    totals = horizon_total(actual, horizon)
    n = actual.shape[0]
    arrivals = np.zeros((n, test_end + lead + 1))
    on_hand = None
    record = {k: np.zeros((n, test_end)) for k in ["demand", "filled", "end_stock", "received", "ordered"]}
    start_stock = None
    for t in range(warmup_start, test_end):
        level = F[:, t] + safety_stock(F, totals, t, horizon, pool_start, target, rule)
        level = np.ceil(np.maximum(level, 0))
        if on_hand is None:                       # warm-up begins fully stocked
            on_hand = level.copy()
            start_stock = level.copy()
        record["received"][:, t] = arrivals[:, t]
        on_hand = on_hand + arrivals[:, t]
        on_order = arrivals[:, t + 1:].sum(axis=1)
        quantity = np.maximum(level - on_hand - on_order, 0)
        arrivals[:, t + lead] += quantity
        filled = np.minimum(on_hand, actual[:, t])
        on_hand = on_hand - filled
        record["demand"][:, t], record["filled"][:, t] = actual[:, t], filled
        record["end_stock"][:, t], record["ordered"][:, t] = on_hand, quantity
    record["start_stock"] = start_stock
    window = slice(test_start, test_end)
    demand, filled = record["demand"][:, window], record["filled"][:, window]
    result = pd.DataFrame({
        "demand": demand.sum(axis=1), "filled": filled.sum(axis=1),
        "units_short": (demand - filled).sum(axis=1),
        "avg_stock": record["end_stock"][:, window].mean(axis=1),
        "weeks_without_shortage": ((demand - filled) < 1e-9).mean(axis=1)})
    return result, record


def run(experiment, rules=RULES, leads=None):
    """Simulate every method, lead time, service target and safety stock rule."""
    level = np.array([max(experiment.actual[i, s:experiment.train_end].mean(), 1e-9)
                      for i, s in enumerate(experiment.first)])
    rows, protection_accuracy, per_product = [], [], {}
    for lead in leads or config.LEAD_TIMES:
        horizon = lead + 1
        forecasts = experiment.horizon_forecasts(horizon)
        totals = horizon_total(experiment.actual, horizon)
        origins = np.arange(experiment.val_end, experiment.test_end - horizon + 1)
        for method in fc.METHODS:
            error = forecasts[method][:, origins] - totals[:, origins]
            rmsse = np.sqrt((error ** 2).mean(axis=1) / experiment.scale_sq)
            for name in config.CLASSES:
                members = experiment.classes == name
                if members.any():
                    protection_accuracy.append({"lead_time": lead, "class": name, "method": method,
                                                "protection_RMSSE": rmsse[members].mean()})
            for rule in rules:
                for target in config.CURVE_TARGETS:
                    result, _ = simulate(forecasts[method], experiment.actual, lead, target, rule,
                                         experiment.pool_start, experiment.train_end,
                                         experiment.val_end, experiment.test_end)
                    result["weeks_of_stock"] = result.avg_stock / level
                    result["weeks_short"] = result.units_short / level
                    result["product_fill_rate"] = np.where(
                        result.demand > 0, result.filled / result.demand.replace(0, np.nan), np.nan)
                    if rule == "normal":
                        per_product[(lead, method, target)] = (result.product_fill_rate.to_numpy(),
                                                               result.weeks_of_stock.to_numpy())
                    for name in config.CLASSES:
                        part = result[experiment.classes == name]
                        if part.empty:
                            continue
                        rows.append({
                            "lead_time": lead, "rule": rule, "service_target": target,
                            "class": name, "method": method,
                            "fill_rate": part.product_fill_rate.mean(),
                            "fill_rate_all_units": part.filled.sum() / part.demand.sum(),
                            "avg_units_held_per_product": part.avg_stock.mean(),
                            "weeks_of_stock": part.weeks_of_stock.mean(),
                            "units_short_total": part.units_short.sum(),
                            "weeks_of_demand_short": part.weeks_short.mean(),
                            "weeks_without_shortage": part.weeks_without_shortage.mean()})
    return pd.DataFrame(rows), pd.DataFrame(protection_accuracy), per_product


def _curve(fill, stock):
    """Fill rate must rise with stock for interpolation: keep the running best."""
    fill = np.maximum.accumulate(fill)
    stock = np.maximum.accumulate(stock)
    unique, index = np.unique(fill, return_index=True)
    return unique, stock[index]


def _frontier(group):
    group = group.sort_values("service_target")
    return _curve(group.fill_rate.to_numpy(), group.weeks_of_stock.to_numpy())


def stock_needed(curves):
    """Average stock each curve needs over the range of fill rates that ALL of them reach."""
    low = max(c[0].min() for c in curves.values())
    high = min(c[0].max() for c in curves.values())
    if high <= low:
        return None, low, high
    levels = np.linspace(low, high, 21)
    return pd.Series({k: np.interp(levels, f, s).mean() for k, (f, s) in curves.items()}), low, high


def bootstrap_rankings(per_product, errors, classes, draws=500):
    """Resample products to see how much the accuracy-vs-stock result depends on the sample.

    errors: table of test RMSSE with one row per product and one column per method.
    """
    rng = np.random.default_rng(config.SEED)
    methods = [m for m in fc.METHODS if m != "Zero"]
    targets = config.CURVE_TARGETS
    rows = []
    for lead in config.LEAD_TIMES:
        fill = np.array([[per_product[(lead, m, t)][0] for t in targets] for m in methods])
        stock = np.array([[per_product[(lead, m, t)][1] for t in targets] for m in methods])
        for name in config.CLASSES:
            members = np.flatnonzero(classes == name)
            if len(members) < 2:
                continue
            same, extra = [], []
            for _ in range(draws):
                pick = rng.choice(members, size=len(members), replace=True)
                with np.errstate(invalid="ignore"):
                    mean_fill = np.nanmean(fill[:, :, pick], axis=2)
                mean_stock = stock[:, :, pick].mean(axis=2)
                score, _, _ = stock_needed({m: _curve(mean_fill[k], mean_stock[k])
                                            for k, m in enumerate(methods)})
                if score is None:
                    continue
                accurate = errors.iloc[pick][methods].mean().idxmin()
                same.append(accurate == score.idxmin())
                extra.append(100 * (score[accurate] / score.min() - 1))
            if not same:
                continue
            rows.append({"lead_time": lead, "class": name, "resamples": len(same),
                         "share_same_winner": np.mean(same),
                         "extra_stock_pct_median": np.median(extra),
                         "extra_stock_pct_low_2.5": np.percentile(extra, 2.5),
                         "extra_stock_pct_high_97.5": np.percentile(extra, 97.5)})
    return pd.DataFrame(rows)


def compare_versions(results_by_version, base):
    """Gap 3: stock each cleaning version needs, for the same method and the same fill rates."""
    rows = []
    stacked = pd.concat([r[(r.rule == "normal") & (r.method != "Zero")].assign(version=v)
                         for v, r in results_by_version.items()])
    for (lead, name, method), group in stacked.groupby(["lead_time", "class", "method"]):
        score, low, high = stock_needed({v: _frontier(g) for v, g in group.groupby("version")})
        if score is None:
            continue
        for version in score.index:
            rows.append({"lead_time": lead, "class": name, "method": method, "version": version,
                         "compared_fill_rate_from": low, "compared_fill_rate_to": high,
                         "weeks_of_stock_needed": score[version],
                         "change_vs_A_pct": 100 * (score[version] / score[base] - 1)})
    return pd.DataFrame(rows)


def compare_rankings(results, accuracy, protection):
    """Stock needed to reach the SAME fill rates, compared with the accuracy ranking."""
    detail, correlation = [], []
    normal = results[(results.rule == "normal") & (results.method != "Zero")]
    for (lead, name), group in normal.groupby(["lead_time", "class"]):
        score, low, high = stock_needed({m: _frontier(g) for m, g in group.groupby("method")})
        if score is None:
            continue
        acc = accuracy[(accuracy["class"] == name)].set_index("method")
        prot = protection[(protection.lead_time == lead) & (protection["class"] == name)].set_index("method")
        table = pd.DataFrame({"weeks_of_stock_needed": score,
                              "MAE": acc.MAE, "MASE": acc.MASE, "RMSSE": acc.RMSSE,
                              "protection_RMSSE": prot.protection_RMSSE,
                              "abs_scaled_bias": acc.scaled_bias.abs()}).loc[score.index]
        ranks = table.rank(method="min")
        for method in table.index:
            row = {"lead_time": lead, "class": name, "method": method,
                   "compared_fill_rate_from": low, "compared_fill_rate_to": high,
                   "weeks_of_stock_needed": table.weeks_of_stock_needed[method],
                   "stock_rank": int(ranks.weeks_of_stock_needed[method])}
            for metric in ["MAE", "MASE", "RMSSE", "protection_RMSSE", "abs_scaled_bias"]:
                row[f"{metric}_rank"] = int(ranks[metric][method])
            detail.append(row)
        for metric in ["MAE", "MASE", "RMSSE", "protection_RMSSE", "abs_scaled_bias"]:
            correlation.append({
                "lead_time": lead, "class": name, "accuracy_measure": metric,
                "most_accurate": table[metric].idxmin(), "least_stock": score.idxmin(),
                "same_winner": table[metric].idxmin() == score.idxmin(),
                "rank_correlation": spearmanr(table[metric], table.weeks_of_stock_needed)[0],
                "extra_stock_if_chosen_by_accuracy_pct":
                    100 * (score[table[metric].idxmin()] / score.min() - 1)})
    return pd.DataFrame(detail), pd.DataFrame(correlation)
