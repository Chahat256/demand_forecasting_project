"""Step 1: read the Excel file.  Step 2: clean it and record every change."""
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

import config

COLUMNS = {"invoice": "invoice", "stockcode": "code", "description": "description",
           "quantity": "qty", "invoicedate": "date", "price": "price",
           "customerid": "customer", "country": "country"}


def find_data_file(project_dir):
    for folder in [project_dir, project_dir.parent, project_dir / "data"]:
        candidate = folder / config.DATA_FILE
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"Could not find {config.DATA_FILE}. Keep this project folder inside the folder "
        f"that has the Excel file (looked in {project_dir} and {project_dir.parent}).")


def read_excel(path, cache_dir, log):
    """Reading Excel is slow, so a copy is cached. The cache is rebuilt if the file changes."""
    cache = cache_dir / "raw_data.pkl"
    stamp = (path.stat().st_size, int(path.stat().st_mtime), pd.__version__)
    if cache.exists():
        try:
            with open(cache, "rb") as handle:
                saved_stamp, sheets = pickle.load(handle)
            if saved_stamp == stamp:
                log(f"Loaded cached copy of {path.name}")
                return sheets
        except Exception:
            pass
    log(f"Reading {path.name} (about 1-3 minutes the first time)...")
    book = pd.read_excel(path, sheet_name=None, engine="openpyxl",
                         dtype={"Invoice": object, "StockCode": object})
    sheets = []
    for name, frame in book.items():
        frame = frame.rename(columns={c: COLUMNS.get(str(c).replace(" ", "").lower(), c)
                                      for c in frame.columns})
        missing = set(COLUMNS.values()) - set(frame.columns)
        if missing:
            raise ValueError(f"Sheet '{name}' is missing columns: {sorted(missing)}")
        frame = frame[list(COLUMNS.values())].copy()
        frame["invoice"] = frame["invoice"].astype(str).str.strip().str.upper()
        frame["code"] = frame["code"].astype(str).str.strip().str.upper()
        frame["date"] = pd.to_datetime(frame["date"])
        sheets.append((name, frame))
        log(f"  sheet '{name}': {len(frame):,} rows, {frame.date.min()} to {frame.date.max()}")
    sheets.sort(key=lambda item: item[1]["date"].min())
    cache_dir.mkdir(parents=True, exist_ok=True)
    with open(cache, "wb") as handle:
        pickle.dump((stamp, sheets), handle)
    return sheets


def _is_sale(frame):
    return (~frame.invoice.str.startswith("C")) & (frame.qty > 0) & (frame.price > 0)


def clean(sheets, log):
    """Returns (sales, returns, cleaning_log, excluded_codes, quality_table)."""
    steps = []
    raw_rows = sum(len(f) for _, f in sheets)

    def record(step, removed, left, reason):
        steps.append({"step": step, "rows_removed": int(removed), "rows_left": int(left),
                      "reason": reason})
        log(f"  {step}: removed {removed:,}, {left:,} left")

    # 1. The two yearly sheets repeat the same days in December 2010.
    parts = []
    for position, (name, frame) in enumerate(sheets):
        if position + 1 < len(sheets):
            following = sheets[position + 1][1]
            start = following.date.min()
            overlap_here = frame[frame.date >= start]
            overlap_next = following[following.date <= frame.date.max()]
            if len(overlap_here):
                keys = list(frame.columns)
                same = (overlap_here.groupby(keys, dropna=False).size().sort_index()
                        .equals(overlap_next.groupby(keys, dropna=False).size().sort_index()))
                log(f"  overlap between sheets: {len(overlap_here):,} rows, identical = {same}")
                if not same:
                    raise ValueError("The overlapping rows in the two sheets are not identical. "
                                     "Check the data file before going on.")
            frame = frame[frame.date < start]
        parts.append(frame)
    data = pd.concat(parts, ignore_index=True)
    record("1. Remove days repeated in both sheets", raw_rows - len(data), len(data),
           "Same transactions appear in both sheets")

    quality = pd.DataFrame({
        "measure": ["rows after removing overlap", "missing customer ID", "missing description",
                    "cancellation rows (invoice starts with C)", "rows with quantity <= 0",
                    "rows with price <= 0", "exact duplicate rows"],
        "count": [len(data), data.customer.isna().sum(), data.description.isna().sum(),
                  data.invoice.str.startswith("C").sum(), (data.qty <= 0).sum(),
                  (data.price <= 0).sum(), data.duplicated().sum()]})

    # 2. Postage, manual entries, fees, vouchers and test rows are not products.
    is_product = data.code.str.match(config.PRODUCT_CODE_PATTERN)
    excluded = (data[~is_product].groupby("code")
                .agg(rows=("qty", "size"), units=("qty", "sum"), example=("description", "first"))
                .sort_values("rows", ascending=False).reset_index())
    before = len(data)
    data = data[is_product]
    record("2. Remove non-product codes", before - len(data), len(data),
           "Postage, manual lines, discounts, fees, vouchers, test codes")

    # 3. Exact duplicates.
    if config.DROP_EXACT_DUPLICATES:
        before = len(data)
        data = data.drop_duplicates()
        record("3. Remove exact duplicate rows", before - len(data), len(data),
               "All eight columns identical (assumed double entry)")

    # 4. Zero or negative price: write-offs, damaged stock, free items.
    before = len(data)
    data = data[data.price > 0]
    record("4. Remove rows with price <= 0", before - len(data), len(data),
           "Stock adjustments and free lines, not customer demand")

    # 5. Split into sales and cancellations/returns. Anything else is invalid.
    cancel = data.invoice.str.startswith("C")
    sales = data[_is_sale(data)].copy()
    returns = data[cancel & (data.qty < 0)].copy()
    record("5. Remove other invalid rows", len(data) - len(sales) - len(returns),
           len(sales) + len(returns), "Non-cancellation with negative quantity, or positive cancellation")
    record("6. Set cancellation rows aside (used only in the 'net' version)", len(returns),
           len(sales), "Kept separately for the returns-netted version")
    returns["qty"] = -returns["qty"]

    for frame in (sales, returns):
        day = frame.date.dt.normalize()
        frame["week"] = day - pd.to_timedelta(day.dt.weekday, unit="D")   # Monday of that week
    return sales, returns, pd.DataFrame(steps), excluded, quality


def trading_calendar(sales, last_timestamp, log):
    """Weeks in which the business sold something. The unfinished last week is dropped."""
    weeks = pd.DatetimeIndex(np.sort(sales.week.unique()))
    last_week = weeks[-1]
    if pd.Timestamp(last_timestamp).normalize() < last_week + pd.Timedelta(days=6):
        log(f"  dropping unfinished last week starting {last_week.date()}")
        weeks = weeks[:-1]
    full = pd.date_range(weeks[0], weeks[-1], freq="7D")
    closed = full.difference(weeks)
    log(f"  {len(weeks)} trading weeks; closed weeks left out: "
        f"{', '.join(str(d.date()) for d in closed) or 'none'}")
    return weeks


def large_reversed_orders(sales, returns, weeks, min_units=1000):
    """Big sales later cancelled by the same customer for the same quantity (for your data chapter)."""
    keys = ["customer", "code", "qty"]
    merged = sales.dropna(subset=["customer"]).merge(
        returns.dropna(subset=["customer"]), on=keys, suffixes=("_sale", "_cancel"))
    merged = merged[(merged.qty >= min_units) & (merged.date_cancel >= merged.date_sale)]
    merged = merged.sort_values("date_cancel").drop_duplicates(["invoice_sale", "code", "qty"])
    merged["days_to_cancel"] = (merged.date_cancel - merged.date_sale).dt.days
    return merged[["code", "qty", "date_sale", "date_cancel", "days_to_cancel",
                   "invoice_sale", "invoice_cancel"]].sort_values("qty", ascending=False)
