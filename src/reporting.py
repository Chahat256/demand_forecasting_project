"""Saves the result tables and draws the charts."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

import config
from src import forecasting as fc

COLORS = {"Zero": "#8a8a8a", "Naive": "#257de0", "Moving average": "#f47230", "SES": "#00b894",
          "Croston": "#f2a600", "SBA": "#ee7fac", "TSB": "#008a17", "Random forest": "#6a4ce2"}
MARKERS = {"Zero": "x", "Naive": "o", "Moving average": "s", "SES": "^", "Croston": "D",
           "SBA": "v", "TSB": "P", "Random forest": "*"}
BLUE, ORANGE, LIGHT = "#257de0", "#f47230", "#c9c9c9"

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "axes.axisbelow": True,
                     "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight"})


def save_tables(T, out):
    for name, table in T.items():
        table.to_csv(out / "tables" / f"{name}.csv", index=False)
    skip = {"accuracy_each_product"}
    with pd.ExcelWriter(out / "all_results.xlsx", engine="openpyxl") as writer:
        index = pd.DataFrame({"sheet": [n[:31] for n in T if n not in skip]})
        index.to_excel(writer, sheet_name="contents", index=False)
        for name, table in T.items():
            if name in skip:
                continue
            numeric = table.select_dtypes("number").columns
            table.round({c: 4 for c in numeric}).to_excel(writer, sheet_name=name[:31], index=False)
        for sheet in writer.sheets.values():
            sheet.freeze_panes = "A2"
            for column in sheet.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in column[:60])
                sheet.column_dimensions[column[0].column_letter].width = min(max(width + 2, 10), 60)


def _finish(fig, path):
    fig.savefig(path)
    plt.close(fig)


def fig_weekly_sales(T, info, folder):
    weekly = T["weekly_totals"]
    e = info["experiments"]["main"]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.plot(weekly.week_start, weekly.units_A / 1000, color=BLUE, lw=2)
    for start, end, label, shade in [(e.train_end, e.val_end, "validation", "#eeeeee"),
                                     (e.val_end, e.test_end, "main test", "#fde3d3")]:
        ax.axvspan(info["weeks"][start], info["weeks"][end - 1], color=shade, zorder=0, label=label)
    ax.set(title="Units sold per week (all products, after cleaning)", ylabel="thousand units")
    ax.legend(frameon=False)
    _finish(fig, folder / "01_weekly_sales.png")


def fig_classes(info, folder):
    s = info["setup"]["main"]
    table, sample = s["table"], s["sample"]
    eligible = table[table.eligible]
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    ax.scatter(eligible.adi, eligible.cv2, s=8, color=LIGHT, label="eligible products")
    picked = table.iloc[sample]
    ax.scatter(picked.adi, picked.cv2, s=18, color=BLUE, label="sampled for the study")
    ax.axvline(config.ADI_CUTOFF, color="#444444", lw=1)
    ax.axhline(config.CV2_CUTOFF, color="#444444", lw=1)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([1, 1.32, 2, 3, 5, 10])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.get_xaxis().set_minor_formatter(matplotlib.ticker.NullFormatter())
    box = dict(fc="white", ec="none", alpha=0.85)
    for x, y, name, h, v in [(0.02, 0.98, "Erratic", "left", "top"), (0.98, 0.98, "Lumpy", "right", "top"),
                             (0.02, 0.02, "Smooth", "left", "bottom"),
                             (0.98, 0.02, "Intermittent", "right", "bottom")]:
        ax.text(x, y, name, transform=ax.transAxes, ha=h, va=v, fontweight="bold", bbox=box)
    ax.set(title="Demand classes (training weeks only)", xlabel="ADI (average weeks between sales)",
           ylabel="CV squared of sale sizes")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    _finish(fig, folder / "02_demand_classes.png")


def fig_accuracy(T, info, folder):
    blues = LinearSegmentedColormap.from_list("blues", ["#eef5fd", "#9cc5f2"])
    groups = config.CLASSES + ["All products"]
    for key, name in info["window_names"].items():
        table = T["accuracy_test"][T["accuracy_test"].test_window == name]
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
        for ax, metric in zip(axes, ["RMSSE", "MASE"]):
            grid = table.pivot(index="method", columns="class", values=metric).loc[fc.METHODS]
            grid = grid[[g for g in groups if g in grid.columns]]
            relative = grid / grid.drop("Zero").min()
            ax.imshow(-relative.clip(upper=1.35).to_numpy(), cmap=blues, aspect="auto")
            ax.grid(False)
            for r in range(grid.shape[0]):
                for c in range(grid.shape[1]):
                    best = grid.index[r] != "Zero" and np.isclose(relative.iat[r, c], 1)
                    ax.text(c, r, f"{grid.iat[r, c]:.3f}", ha="center", va="center",
                            fontweight="bold" if best else "normal")
            ax.set_xticks(range(grid.shape[1]), grid.columns, rotation=20)
            ax.set_yticks(range(grid.shape[0]), grid.index)
            ax.set_title(f"{metric} (lower is better; best in bold)")
        fig.suptitle(f"Forecast error by demand class: {name}")
        _finish(fig, folder / f"03_accuracy_{key}.png")


def fig_tradeoff(T, info, folder):
    runs = T["inventory_all_runs"]
    for key, name in info["window_names"].items():
        for lead in config.LEAD_TIMES:
            part = runs[(runs.test_window == name) & (runs.lead_time == lead) & (runs.rule == "normal")]
            fig, axes = plt.subplots(2, 2, figsize=(11, 8))
            for ax, cls in zip(axes.ravel(), config.CLASSES):
                for method in fc.METHODS:
                    line = part[(part["class"] == cls) & (part.method == method)].sort_values("service_target")
                    ax.plot(line.weeks_of_stock, 100 * line.fill_rate, marker=MARKERS[method], ms=5,
                            lw=2 if method != "Zero" else 1.2, ls="--" if method == "Zero" else "-",
                            color=COLORS[method], label=method)
                ax.set_title(cls)
                ax.set_xlabel("average stock held (weeks of average demand)")
                ax.set_ylabel("fill rate (%)")
            handles, labels = axes[0, 0].get_legend_handles_labels()
            fig.legend(handles, labels, loc="lower center", ncol=8, frameon=False, bbox_to_anchor=(0.5, -0.03))
            fig.suptitle(f"Stock vs fill rate, lead time {lead} week(s): {name}\n"
                         "Higher and further left is better. Points are service targets 50% to 99%.")
            fig.tight_layout()
            _finish(fig, folder / f"04_stock_vs_fill_{key}_lead{lead}.png")


def fig_rank_compare(T, info, folder):
    ranks = T["accuracy_vs_stock_ranking"]
    for key, name in info["window_names"].items():
        part = ranks[ranks.test_window == name]
        if part.empty:
            continue
        fig, axes = plt.subplots(len(config.LEAD_TIMES), 4, figsize=(13, 3.4 * len(config.LEAD_TIMES)),
                                 squeeze=False)
        for r, lead in enumerate(config.LEAD_TIMES):
            for c, cls in enumerate(config.CLASSES):
                ax = axes[r, c]
                cell = part[(part.lead_time == lead) & (part["class"] == cls)]
                for _, row in cell.iterrows():
                    ax.scatter(row.RMSSE_rank, row.stock_rank, color=COLORS[row.method],
                               marker=MARKERS[row.method], s=70, label=row.method)
                ax.plot([1, 7], [1, 7], color="#999999", lw=1, ls=":")
                ax.set(xlim=(0.5, 7.5), ylim=(7.5, 0.5), title=f"{cls}, lead {lead}",
                       xlabel="accuracy rank (RMSSE)", ylabel="stock rank")
        found = {}
        for ax in axes.ravel():
            for handle, label in zip(*ax.get_legend_handles_labels()):
                found[label] = handle
        fig.legend(found.values(), found.keys(), loc="lower center", ncol=7, frameon=False,
                   bbox_to_anchor=(0.5, -0.04))
        fig.suptitle(f"Accuracy rank vs stock rank (on the dotted line = both agree; 1 = best): {name}")
        fig.tight_layout()
        _finish(fig, folder / f"05_accuracy_vs_stock_rank_{key}.png")


def fig_cleaning(T, info, folder):
    data = T["cleaning_accuracy"]
    data = data[data.method != "Zero"]
    versions = list(data.version.unique())
    methods = fc.METHODS[1:]
    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    for ax, (key, name) in zip(axes, info["window_names"].items()):
        part = data[(data.test_window == name) & (data["class"] == "All products")]
        x = np.arange(len(methods))
        for k, (version, color) in enumerate(zip(versions, [BLUE, ORANGE, "#00b894"])):
            values = part[part.version == version].set_index("method").RMSSE.reindex(methods)
            ax.bar(x + (k - 1) * 0.27, values, 0.25, color=color, label=version)
            for xi, value in zip(x, values):
                ax.text(xi + (k - 1) * 0.27, value, f"{value:.2f}", ha="center", va="bottom", fontsize=7)
        ax.set(title=name, ylabel="RMSSE (lower is better)")
        ax.set_xticks(x, methods)
        ax.margins(y=0.15)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.04))
    fig.suptitle("Effect of cleaning choices on forecast error (all sampled products)")
    fig.tight_layout()
    _finish(fig, folder / "06_cleaning_versions.png")


def fig_safety_stock(T, info, folder):
    data = T["safety_stock_rules"]
    fig, axes = plt.subplots(len(info["window_names"]), len(config.LEAD_TIMES), figsize=(10, 7),
                             sharey=True, squeeze=False)
    for r, (key, name) in enumerate(info["window_names"].items()):
        for c, lead in enumerate(config.LEAD_TIMES):
            ax = axes[r, c]
            part = data[(data.test_window == name) & (data.lead_time == lead)]
            mean = part.groupby(["rule", "service_target"]).weeks_without_shortage.mean()
            targets = [100 * t for t in config.REPORT_TARGETS]
            for rule, color, marker in [("normal", BLUE, "o"), ("empirical", ORANGE, "s")]:
                ax.plot(targets, 100 * mean.loc[rule].reindex(config.REPORT_TARGETS), color=color,
                        marker=marker, lw=2, label=f"{rule} rule")
            ax.plot(targets, targets, color="#999999", ls=":", label="target met exactly")
            ax.set(title=f"{name.split(' (')[0]}, lead {lead}", xlabel="target service level (%)",
                   ylabel="weeks without shortage (%)")
    axes[0, 0].legend(frameon=False)
    fig.suptitle("Safety stock rules: achieved vs target (average over classes and methods)")
    fig.tight_layout()
    _finish(fig, folder / "07_safety_stock_rules.png")


def fig_examples(info, folder):
    """One typical product per class: the one with the middle RMSSE under SES."""
    e = info["experiments"]["main"]
    sample = info["setup"]["main"]["sample"]
    fig, axes = plt.subplots(4, 1, figsize=(10, 11), sharex=True)
    for ax, cls in zip(axes, config.CLASSES):
        members = np.flatnonzero(e.classes == cls)
        if not len(members):
            continue
        error = ((e.F["SES"][members][:, e.test] - e.actual[members][:, e.test]) ** 2).mean(1) / e.scale_sq[members]
        i = members[np.argsort(error)[len(members) // 2]]
        window = np.arange(e.train_end - 26, e.test_end)
        ax.plot(info["weeks"][window], e.actual[i, window], color="#333333", lw=1.5, label="actual")
        for method in ["SES", "TSB", "Random forest"]:
            ax.plot(info["weeks"][e.test], e.F[method][i, e.test], color=COLORS[method], lw=2, label=method)
        ax.set_title(f"{cls}: product {info['panel'].products[sample[i]]}")
        ax.set_ylabel("units per week")
    axes[0].legend(frameon=False, ncol=4)
    fig.suptitle("Example one-week-ahead forecasts in the main test")
    fig.tight_layout()
    _finish(fig, folder / "08_example_forecasts.png")


def figures(T, info, folder):
    fig_weekly_sales(T, info, folder)
    fig_classes(info, folder)
    fig_accuracy(T, info, folder)
    fig_tradeoff(T, info, folder)
    fig_rank_compare(T, info, folder)
    fig_cleaning(T, info, folder)
    fig_safety_stock(T, info, folder)
    fig_examples(info, folder)
