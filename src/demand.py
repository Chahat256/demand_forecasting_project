"""Step 3: weekly product demand, the three cleaning versions and demand classes."""
import numpy as np
import pandas as pd

import config

VERSIONS = {"A_cancellations_removed": "A: cancellations removed",
            "B_returns_netted": "B: returns subtracted",
            "C_large_orders_capped": "C: large orders capped"}


def _matrix(frame, products, weeks, value="qty", how="sum"):
    table = frame.pivot_table(index="code", columns="week", values=value, aggfunc=how)
    return table.reindex(index=products, columns=weeks)


class Panel:
    """Weekly matrices: one row per product, one column per trading week."""

    def __init__(self, sales, returns, weeks):
        self.weeks = weeks
        sales = sales[sales.week.isin(weeks)]
        returns = returns[returns.week.isin(weeks)]
        self.sales = sales
        self.products = np.sort(sales.code.unique())
        self.gross = _matrix(sales, self.products, weeks).fillna(0).to_numpy(float)
        self.returned = _matrix(returns, self.products, weeks).fillna(0).to_numpy(float)
        self.price = _matrix(sales, self.products, weeks, "price", "median").to_numpy(float)
        self.first = (self.gross > 0).argmax(axis=1)     # week of first sale
        self.orders = (sales.groupby(["code", "invoice", "week"], as_index=False)["qty"].sum())

    def net(self):
        # A return is subtracted in the week it is recorded (the only moment it is known).
        return np.maximum(self.gross - self.returned, 0)

    def capped(self, train_end):
        """Cap each product's order quantities. Cap levels come from training weeks only."""
        train = self.orders[self.orders.week < self.weeks[train_end]]
        stats = train.groupby("code").qty.agg(["size", lambda q: q.quantile(config.LARGE_ORDER_QUANTILE)])
        stats.columns = ["n", "cap"]
        caps = stats.loc[stats.n >= config.MIN_ORDERS_FOR_CAP, "cap"]
        cap = self.orders.code.map(caps).fillna(np.inf)
        orders = self.orders.assign(qty=np.minimum(self.orders.qty, np.ceil(cap)))
        matrix = _matrix(orders, self.products, self.weeks).fillna(0).to_numpy(float)
        return matrix, caps


def classify(gross, first, train_end):
    """ADI and CV squared for every product, using weeks before train_end only."""
    n = gross.shape[0]
    rows = []
    for i in range(n):
        start = first[i]
        if start >= train_end:
            rows.append((np.nan, np.nan, 0, 0, False))
            continue
        history = gross[i, start:train_end]
        nonzero = history[history > 0]
        if len(nonzero) == 0:
            rows.append((np.nan, np.nan, len(history), 0, False))
            continue
        adi = len(history) / len(nonzero)
        cv2 = (nonzero.std() / nonzero.mean()) ** 2
        recent = history[-config.ACTIVE_WITHIN_WEEKS:].sum() > 0
        eligible = (len(history) >= config.MIN_HISTORY_WEEKS
                    and len(nonzero) >= config.MIN_NONZERO_WEEKS and recent)
        rows.append((adi, cv2, len(history), len(nonzero), eligible))
    table = pd.DataFrame(rows, columns=["adi", "cv2", "history_weeks", "nonzero_weeks", "eligible"])
    low_adi, low_cv2 = table.adi < config.ADI_CUTOFF, table.cv2 < config.CV2_CUTOFF
    table["class"] = np.select(
        [low_adi & low_cv2, low_adi & ~low_cv2, ~low_adi & low_cv2], config.CLASSES[:3],
        default=config.CLASSES[3])
    return table


def draw_sample(table, seed):
    rng = np.random.default_rng(seed)
    chosen = []
    for name in config.CLASSES:
        pool = table.index[(table.eligible) & (table["class"] == name)].to_numpy()
        take = min(config.SAMPLE_PER_CLASS, len(pool))
        chosen.extend(rng.choice(pool, size=take, replace=False))
    return np.sort(np.array(chosen, dtype=int))
