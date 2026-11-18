"""Render the three Milestone 5 report figures from the saved analysis results."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np

from plot_what_if import plot_what_if


ROOT = Path(__file__).resolve().parent
INK = "#142e40"
BLUE = "#365d7a"
TEAL = "#006b61"
RUST = "#985025"
GRID = "#dce5ea"
STYLE = {
    "font.family": "DejaVu Sans", "font.size": 11, "text.color": INK,
    "axes.labelcolor": INK, "axes.titlecolor": INK, "xtick.color": INK,
    "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": GRID, "axes.axisbelow": True, "savefig.facecolor": "white",
    "pdf.fonttype": 42,
}


def plot_sensitivity(scenarios):
    demand = sorted((float(k.split("_")[1]), r) for k, r in scenarios.items() if k.startswith("demand_"))
    factors = [k for k, _ in demand]
    fig = plt.figure(figsize=(11.2, 7.6))
    fig.text(.065, .945, "Sensitivity analysis", weight="bold", size=22)
    fig.text(.065, .901, "How demand and cost assumptions affect the modeled schedule", size=11, color=BLUE)
    layout = fig.add_gridspec(2, 2, left=.18, right=.95, top=.815, bottom=.11,
                              height_ratios=[1, .76], hspace=.65, wspace=.32)

    panels = (
        ("objective_usd", "Total cost (USD / day)", INK, 1e6, "${:.2f}M"),
        ("spilled_pax", "Passengers above assigned capacity", TEAL, 1, "{:,.0f}"),
    )
    for index, (column, label, color, scale, fmt) in enumerate(panels):
        ax = fig.add_subplot(layout[0, index])
        values = [float(row[column]) / scale for _, row in demand]
        ax.plot(factors, values, marker="o", lw=2.4, color=color)
        previous = None
        for factor, value in zip(factors, values):
            if value != previous:
                ax.annotate(
                    fmt.format(value), (factor, value), xytext=(0, 8),
                    textcoords="offset points", ha="center", size=9,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.3},
                )
            previous = value
        ax.set_title(label, loc="left", size=12, weight="bold", pad=9)
        ax.set_xticks(factors, [f"{f:.2f}×" for f in factors])
        ax.set_xlabel("Uniform demand multiplier", size=9)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, pos, number_format=fmt: number_format.format(x)))
        ax.grid(axis="y", color=GRID)
        ax.margins(x=.13, y=.23)
        ax.tick_params(axis="x", labelsize=9)
        if column == "spilled_pax":
            ax.set_ylim(bottom=-125)

    ax = fig.add_subplot(layout[1, :])
    settings = (
        ("spill_x0.5", "Spill penalty ×0.5"),
        ("spill_x2.0", "Spill penalty ×2"),
        ("cost_all_x1.10", "Hourly cost +10%"),
        ("cost_all_x1.20", "Hourly cost +20%"),
    )
    changes = [float(scenarios[key]["delta_vs_baseline_usd"]) / 1_000 for key, _ in settings]
    positions = range(len(settings))
    ax.barh(positions, changes, height=.52, color=[TEAL if value < 0 else RUST for value in changes])
    ax.set(yticks=positions, yticklabels=[label for _, label in settings])
    ax.set_xlim(min(0, min(changes)) - 95, max(0, max(changes)) + 110)
    ax.invert_yaxis()
    ax.axvline(0, color=BLUE, lw=.9)
    for index, change in enumerate(changes):
        offset, alignment, sign = (-10, "right", "−") if change < 0 else (10, "left", "+")
        ax.text(change + offset, index, f"{sign}${abs(change):,.1f}k",
                va="center", ha=alignment, size=9, weight="bold")
    ax.grid(axis="x", color=GRID)
    ax.set_title("Cost assumptions", loc="left", size=12, weight="bold", pad=9)
    ax.set_xlabel("Change in daily total cost vs. baseline (USD thousands)", size=10)
    return fig


def plot_monte_carlo(simulations, mc):
    fixed = np.array([float(row["fixed_plan_cost"]) for row in simulations]) / 1e6
    reoptimized = np.array([float(row["reopt_cost"]) for row in simulations]) / 1e6
    spill = np.array([float(row["fixed_plan_spill_pax"]) for row in simulations])
    fig, (cost_ax, spill_ax) = plt.subplots(1, 2, figsize=(11.2, 5.65))
    fig.text(.075, .91, "Monte Carlo simulation", weight="bold", size=22)
    fig.text(
        .075, .852, f'{len(simulations)} simulated days  |  Directional-route demand CV: {mc["cv"]:.0%}',
        size=11, color=BLUE,
    )
    fig.subplots_adjust(left=.075, right=.96, bottom=.19, top=.70, wspace=.25)
    bins = np.histogram_bin_edges(np.concatenate((fixed, reoptimized)), bins=32)
    cost_ax.hist(fixed, bins=bins, color="#8cb1c9", label="Fixed baseline plan")
    cost_ax.hist(reoptimized, bins=bins, histtype="step", lw=1.65, color=TEAL, label="Re-optimized")
    cost_ax.axvline(
        mc["deterministic_cost"] / 1e6, color=RUST, lw=1.4, ls="--",
        label="Deterministic baseline",
    )
    cost_ax.legend(frameon=False, fontsize=8, loc="upper right")
    cost_ax.set(xlabel="Daily total cost (USD millions)", ylabel="Simulated days")
    cost_ax.set_title("Daily costs", loc="left", weight="bold", size=13)

    spill_ax.hist(spill, bins=28, color=TEAL, alpha=.82)
    median = np.median(spill)
    spill_ax.axvline(median, color=INK, lw=1.5, ls="--", label=f"Median: {median:,.0f} passengers")
    spill_ax.legend(frameon=False, fontsize=9, loc="upper right")
    spill_ax.set(xlabel="Passengers above assigned capacity", ylabel="Simulated days")
    spill_ax.set_title("Fixed-plan capacity shortfall", loc="left", weight="bold", size=13)
    spill_ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}"))
    for ax in (cost_ax, spill_ax):
        ax.grid(axis="y", color=GRID)

    saving = mc["value_of_reopt"]["mean"]
    saving_share = mc["value_of_reopt_pct"]
    fig.text(
        .075, .065,
        f"With demand known in advance, re-optimization saves ${saving:,.0f}/day on average ({saving_share:.3%}).",
        color=BLUE, size=10,
    )
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--whatifs", type=Path, default=ROOT / "data" / "whatif_results.csv",
                        help="Path to whatif_results.csv.")
    parser.add_argument("--monte-carlo", type=Path, default=ROOT / "data",
                        help="Folder containing mc_scenarios.csv and mc_summary.json.")
    parser.add_argument("--out", type=Path, default=ROOT / "three-figures")
    args = parser.parse_args()

    with args.whatifs.open(encoding="utf-8", newline="") as source:
        scenarios = {row["scenario"]: row for row in csv.DictReader(source)}
    with (args.monte_carlo / "mc_scenarios.csv").open(encoding="utf-8", newline="") as source:
        simulations = list(csv.DictReader(source))
    summary = json.loads((args.monte_carlo / "mc_summary.json").read_text(encoding="utf-8"))
    if not simulations or len(simulations) != summary["n"]:
        raise ValueError("Monte Carlo CSV row count must match the summary.")

    args.out.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(STYLE):
        charts = (
            ("01-Sensitivity", plot_sensitivity(scenarios)),
            ("02-What-If", plot_what_if(scenarios)),
            ("03-Monte-Carlo", plot_monte_carlo(simulations, summary)),
        )
        for name, figure in charts:
            figure.savefig(args.out / f"{name}.png", dpi=240 if name == "02-What-If" else 200)
            figure.savefig(args.out / f"{name}.pdf")
            plt.close(figure)
    print(f"Three PNGs and three PDFs saved to {args.out}")


if __name__ == "__main__":
    main()
