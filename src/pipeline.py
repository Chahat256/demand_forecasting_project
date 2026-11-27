"""Runs every step in order."""
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

import config
from src import checks, data_prep, demand, evaluation, inventory, reporting

WINDOW_NAMES = {"main": "Main test (pre-Christmas)", "earlier": "Earlier test (non-holiday)"}


class Logger:
    def __init__(self, path):
        self.handle = open(path, "w", encoding="utf-8")
        self.start = time.time()

    def __call__(self, message):
        line = f"[{time.time() - self.start:6.0f}s] {message}"
        print(line, flush=True)
        self.handle.write(line + "\n")
        self.handle.flush()


def windows(total_weeks):
    """(end of training, end of validation, end of test) as week positions."""
    v, t = config.VALIDATION_WEEKS, config.TEST_WEEKS
    main_window = (total_weeks - t - v, total_weeks - t, total_weeks)
    end = main_window[0]                      # earlier test ends where the main validation starts
    return {"main": main_window, "earlier": (end - t - v, end - t, end)}


def main(project_dir):
    warnings.filterwarnings("ignore", category=FutureWarning)
    np.random.seed(config.SEED)
    out = Path(project_dir) / "outputs"
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    log = Logger(out / "run_log.txt")
    T = {}                                    # every result table, by name

    log("STEP 1/7  Reading data")
    path = data_prep.find_data_file(Path(project_dir))
    sheets = data_prep.read_excel(path, Path(project_dir) / "cache", log)
    last_timestamp = max(f.date.max() for _, f in sheets)
    raw_rows = sum(len(f) for _, f in sheets)

    log("STEP 2/7  Cleaning")
    sales, returns, T["cleaning_steps"], T["excluded_codes"], T["data_quality"] = data_prep.clean(sheets, log)
    weeks = data_prep.trading_calendar(sales, last_timestamp, log)
    T["large_reversed_orders"] = data_prep.large_reversed_orders(sales, returns, weeks)
    panel = demand.Panel(sales, returns, weeks)
    T["weekly_totals"] = pd.DataFrame({
        "week_start": weeks, "units_A": panel.gross.sum(0), "units_returned": panel.returned.sum(0),
        "units_B": panel.net().sum(0), "products_sold": (panel.gross > 0).sum(0)})

    log("STEP 3/7  Weekly demand and demand classes (training weeks only)")
    setup, count_rows, sample_rows = {}, [], []
    for key, window in windows(len(weeks)).items():
        table = demand.classify(panel.gross, panel.first, window[0])
        sample = demand.draw_sample(table, config.SEED)
        setup[key] = {"window": window, "table": table, "sample": sample}
        for name in config.CLASSES:
            eligible = int(((table["class"] == name) & table.eligible).sum())
            chosen = int((table["class"].iloc[sample] == name).sum())
            count_rows.append({"test_window": WINDOW_NAMES[key], "class": name,
                               "eligible_products": eligible, "sampled_products": chosen})
            log(f"  {WINDOW_NAMES[key]}: {name:<12} eligible {eligible:5d}  sampled {chosen}")
        picked = table.iloc[sample][["class", "adi", "cv2", "history_weeks", "nonzero_weeks"]].copy()
        picked.insert(0, "product_code", panel.products[sample])
        names = panel.sales.dropna(subset=["description"]).groupby("code").description.agg(
            lambda x: x.mode().iat[0])
        picked.insert(1, "description", picked.product_code.map(names))
        picked.insert(0, "test_window", WINDOW_NAMES[key])
        sample_rows.append(picked)
    T["class_counts"] = pd.DataFrame(count_rows)
    T["sampled_products"] = pd.concat(sample_rows, ignore_index=True)
    T["test_design"] = pd.DataFrame([{
        "test_window": WINDOW_NAMES[k],
        "training": f"{weeks[0].date()} to week of {weeks[s['window'][0] - 1].date()} ({s['window'][0]} weeks)",
        "validation": f"weeks of {weeks[s['window'][0]].date()} to {weeks[s['window'][1] - 1].date()}",
        "test": f"weeks of {weeks[s['window'][1]].date()} to {weeks[s['window'][2] - 1].date()}"}
        for k, s in setup.items()])

    reversed_table = T["large_reversed_orders"]
    for key, s in setup.items():
        reversed_table[f"in_sample_{key}"] = reversed_table.code.isin(panel.products[s["sample"]])

    log("STEP 4/7  Forecasting (Gaps 1 and 5)")
    experiments, collected = {}, {k: [] for k in [
        "parameters", "accuracy_test", "accuracy_validation", "significance", "validation_vs_test",
        "feature_importance"]}

    def make(key, version, matrix, rows, use_forest=True):
        s = setup[key]
        return evaluation.Experiment(matrix[rows], panel.gross[rows], panel.price[rows], panel.first[rows],
                                     s["table"]["class"].to_numpy()[rows], weeks, s["window"], log,
                                     use_forest=use_forest)

    def tag(frame, key, **extra):
        frame = frame.copy()
        for column, value in reversed(list(extra.items())):
            frame.insert(0, column, value)
        frame.insert(0, "test_window", WINDOW_NAMES[key])
        return frame

    per_product = {}
    for key, s in setup.items():
        log(f"  {WINDOW_NAMES[key]}: tuning on validation weeks, then testing")
        e = make(key, "A", panel.gross, s["sample"])
        experiments[key] = e
        test_products, val_products = e.accuracy(e.test), e.accuracy(e.val)
        test_summary, val_summary = evaluation.summarise(test_products), evaluation.summarise(val_products)
        per_product[key] = test_products.assign(product_code=panel.products[s["sample"]][test_products.row])
        collected["parameters"].append(tag(pd.DataFrame(e.params), key))
        collected["accuracy_test"].append(tag(test_summary, key))
        collected["accuracy_validation"].append(tag(val_summary, key))
        collected["significance"].append(tag(evaluation.significance(test_products), key))
        collected["validation_vs_test"].append(tag(evaluation.validation_vs_test(val_summary, test_summary), key))
        collected["feature_importance"].append(tag(e.importance, key))
        s["summary"] = test_summary
    for name, frames in collected.items():
        T[name] = pd.concat(frames, ignore_index=True)
    T["accuracy_each_product"] = pd.concat(
        [tag(f.drop(columns="row"), k) for k, f in per_product.items()], ignore_index=True)

    log("  self-tests")
    for key, e in experiments.items():
        log(f"  {WINDOW_NAMES[key]}")
        checks.run_all(e, panel.price[setup[key]["sample"]], log)

    log("STEP 5/7  Stock simulation (Gaps 2 and 4)")
    inv, ranking, correlation, boot = [], [], [], []
    inventory_a = {}
    for key, e in experiments.items():
        log(f"  {WINDOW_NAMES[key]}")
        results, protection, each = inventory.run(e)
        inventory_a[key] = results
        errors = per_product[key].pivot(index="row", columns="method", values="RMSSE").sort_index()
        boot.append(tag(inventory.bootstrap_rankings(each, errors, e.classes), key))
        detail, corr = inventory.compare_rankings(results, setup[key]["summary"], protection)
        inv.append(tag(results, key))
        ranking.append(tag(detail, key))
        correlation.append(tag(corr, key))
    T["inventory_all_runs"] = pd.concat(inv, ignore_index=True)
    T["inventory_main_targets"] = T["inventory_all_runs"][
        T["inventory_all_runs"].service_target.isin(config.REPORT_TARGETS)
        & (T["inventory_all_runs"].rule == "normal")].reset_index(drop=True)
    T["accuracy_vs_stock_bootstrap"] = pd.concat(boot, ignore_index=True)
    T["accuracy_vs_stock_ranking"] = pd.concat(ranking, ignore_index=True)
    T["accuracy_vs_stock_summary"] = pd.concat(correlation, ignore_index=True)
    runs = T["inventory_all_runs"]
    T["safety_stock_rules"] = (
        runs[runs.service_target.isin(config.REPORT_TARGETS) & (runs.method != "Zero")]
        .groupby(["test_window", "lead_time", "service_target", "class", "rule"], as_index=False)
        [["weeks_without_shortage", "fill_rate", "weeks_of_stock", "weeks_of_demand_short"]].mean())

    log("STEP 6/7  Cleaning versions (Gap 3)")
    cleaning_acc, cleaning_impact, net_target, cleaning_stock = [], [], [], []
    for key, s in setup.items():
        rows, train_end = s["sample"], s["window"][0]
        capped, caps = panel.capped(train_end)
        matrices = {"A_cancellations_removed": panel.gross, "B_returns_netted": panel.net(),
                    "C_large_orders_capped": capped}
        version_runs = {}
        for version, matrix in matrices.items():
            label = demand.VERSIONS[version]
            log(f"  {WINDOW_NAMES[key]}: version {label}")
            e = experiments[key] if version.startswith("A") else make(key, version, matrix, rows)
            version_runs[label] = (inventory_a[key] if version.startswith("A")
                                   else inventory.run(e, rules=["normal"])[0])
            products = e.accuracy(e.test)
            cleaning_acc.append(tag(evaluation.summarise(products), key, version=label))
            changed = np.abs(matrix[rows] - panel.gross[rows])
            cleaning_impact.append({
                "test_window": WINDOW_NAMES[key], "version": label,
                "input_units_sampled_products": matrix[rows].sum(),
                "change_vs_A_pct": 100 * (matrix[rows].sum() / panel.gross[rows].sum() - 1),
                "product_weeks_changed_pct": 100 * (changed > 1e-9).mean(),
                "products_with_a_cap": int(caps.index.isin(panel.products[rows]).sum())
                if version.startswith("C") else np.nan})
            # Extra view: the same forecasts scored against net sales instead of gross sales
            saved = e.actual
            e.actual = panel.net()[rows]
            net_target.append(tag(evaluation.summarise(e.accuracy(e.test)), key, version=label))
            e.actual = saved
        cleaning_stock.append(tag(inventory.compare_versions(
            version_runs, demand.VERSIONS["A_cancellations_removed"]), key))
    T["cleaning_stock"] = pd.concat(cleaning_stock, ignore_index=True)
    T["cleaning_accuracy"] = pd.concat(cleaning_acc, ignore_index=True)
    T["cleaning_accuracy_net_target"] = pd.concat(net_target, ignore_index=True)
    T["cleaning_impact"] = pd.DataFrame(cleaning_impact)

    log("STEP 7/7  Extra check on ALL eligible products (simple methods), then tables and charts")
    everything = []
    for key, s in setup.items():
        rows = np.flatnonzero(s["table"].eligible.to_numpy())
        e = make(key, "A", panel.gross, rows, use_forest=False)
        everything.append(tag(evaluation.summarise(e.accuracy(e.test)), key))
    T["accuracy_all_eligible"] = pd.concat(everything, ignore_index=True)

    info = {"raw_rows": raw_rows, "clean_sales_rows": len(sales), "weeks": weeks, "panel": panel,
            "setup": setup, "experiments": experiments, "window_names": WINDOW_NAMES}
    reporting.save_tables(T, out)
    reporting.figures(T, info, out / "figures")
    log(f"DONE. Open the folder: {out}")
    log("Tables: all_results.xlsx and tables/   Charts: figures/")
