"""Render publication figures from the saved analysis results in the final report style."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, MaxNLocator, StrMethodFormatter


ROOT = Path(__file__).resolve().parent
INK = "#222222"
GRAY = "#555555"
GRID = "#DDDDDD"
BLUE = "#0072B2"
ORANGE = "#B34807"
FILL = "#D8E6EF"
STYLE = {
    "font.family": "serif",
    "font.serif": ["STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 9.5,
    "axes.labelsize": 9.5,
    "axes.titlesize": 10,
    "axes.labelcolor": INK,
    "axes.titlecolor": INK,
    "axes.edgecolor": GRAY,
    "axes.linewidth": 0.65,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.axisbelow": True,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "xtick.major.size": 2.8,
    "ytick.major.size": 2.8,
    "xtick.major.width": 0.65,
    "ytick.major.width": 0.65,
    "xtick.color": INK,
    "ytick.color": INK,
    "text.color": INK,
    "legend.fontsize": 8.5,
    "legend.frameon": False,
    "legend.handlelength": 1.65,
    "pdf.fonttype": 42,
    "savefig.facecolor": "white",
}


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as source:
        return list(csv.DictReader(source))


def panel(ax, letter, title):
    ax.set_title(f"({letter}) {title}", loc="left", fontweight="bold", pad=6)


def grid(ax, axis):
    ax.grid(axis=axis, color=GRID, linewidth=0.45)


def scenario_feasible(row):
    if row["status"] == "OPTIMAL_WITHIN_CONFIGURED_TOLERANCE":
        return True
    if row["status"] == "INFEASIBLE":
        return False
    raise ValueError(f"Unexpected solver status for {row['scenario']}: {row['status']}")


def sensitivity(scenarios):
    demand = sorted(
        (float(key.split("_")[1]), row)
        for key, row in scenarios.items()
        if key.startswith("demand_")
    )
    factors = np.array([factor for factor, _ in demand])
    total = np.array([float(row["objective_usd"]) for _, row in demand]) / 1e6
    spill = np.array([float(row["spilled_pax"]) for _, row in demand])
    fig, axes = plt.subplots(1, 3, figsize=(6.65, 2.3))
    fig.subplots_adjust(left=0.10, right=0.98, top=0.87, bottom=0.28, wspace=0.68)

    for ax, letter, title, values, ylabel, color, marker in [
        (axes[0], "a", "Total cost", total, "USD million/day", BLUE, "o"),
        (axes[1], "b", "Passenger spill", spill, "Passengers/day", ORANGE, "s"),
    ]:
        panel(ax, letter, title)
        ax.plot(factors, values, color=color, marker=marker, lw=1.25, ms=3.2,
                markeredgewidth=0.65)
        ax.set_xlabel("Demand increase (%)")
        ax.set_ylabel(ylabel, labelpad=4)
        ax.set_xlim(factors.min() - 0.015, factors.max() + 0.015)
        ax.set_xticks(factors, [f"{100 * (x - 1):.0f}" for x in factors])
        grid(ax, "y")
    axes[0].set_yticks([3.2, 3.3, 3.4, 3.5, 3.6])
    axes[0].set_ylim(3.16, 3.64)
    axes[0].yaxis.set_major_formatter(StrMethodFormatter("{x:.1f}"))
    axes[1].set_yticks([0, 800, 1600, 2400])
    axes[1].set_ylim(-100, 2480)
    axes[1].yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))

    cases = ["spill_x0.5", "spill_x2.0", "cost_all_x1.10", "cost_all_x1.20"]
    positions = [0, 1, 2.5, 3.5]
    changes = [float(scenarios[case]["delta_vs_baseline_usd"]) / 1_000 for case in cases]
    ax = axes[2]
    panel(ax, "c", "Cost assumptions")
    ax.bar(positions[:2], changes[:2], width=0.61, color=FILL, edgecolor=BLUE,
           linewidth=0.7, zorder=3, hatch="///")
    ax.bar(positions[2:], changes[2:], width=0.61, color=ORANGE, edgecolor=INK,
           linewidth=0.5, zorder=3)
    ax.axhline(0, color=INK, lw=0.7)
    ax.set_ylabel("Cost change (USD 000/day)", labelpad=4)
    ax.set_xticks(positions, ["0.5×", "2×", "10%", "20%"])
    ax.set_xlim(-0.6, 4.15)
    ax.set_ylim(-170, max(changes) * 1.1)
    ax.yaxis.set_major_locator(FixedLocator([0, 200, 400, 600]))
    grid(ax, "y")
    for center, label in [(0.5, "Spill value"), (3.0, "Hourly increase")]:
        ax.text(center, -0.24, label, transform=ax.get_xaxis_transform(), ha="center", fontsize=8.5)
    return fig


def what_if(scenarios):
    fleet = [
        ("717 +1", "fleet_608_p1"),
        ("717 −1", "fleet_608_m1"),
        ("A321neo +1", "fleet_721_p1"),
        ("A321neo −1", "fleet_721_m1"),
        ("A330 +1", "fleet_696_p1"),
        ("A330 −1", "fleet_696_m1"),
        ("2 717s → 2 A321neos", "renewal_2"),
        ("4 717s → 4 A321neos", "renewal_4"),
    ]
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(6.65, 2.68), gridspec_kw={"width_ratios": [1.4, 1]}
    )
    fig.subplots_adjust(left=0.22, right=0.98, top=0.88, bottom=0.23, wspace=0.51)
    panel(left, "a", "Fleet size and renewal")
    left.set_yticks(range(len(fleet)), [label for label, _ in fleet])
    left.set_ylim(len(fleet) - 0.5, -0.5)
    left.set_xlim(-33, 33)
    left.set_xticks([-30, -15, 0, 15, 30])
    left.set_xlabel("Cost change (USD 000/day)")
    left.tick_params(axis="y", length=0)
    left.spines["left"].set_visible(False)
    left.axvline(0, color=GRAY, lw=0.7)
    grid(left, "x")
    for index, (_, key) in enumerate(fleet):
        row = scenarios[key]
        if not scenario_feasible(row):
            left.text(
                0.98, index, "Infeasible", transform=left.get_yaxis_transform(),
                ha="right", va="center", fontsize=8.5, color=GRAY,
                bbox={"fc": "white", "ec": "none", "pad": 0.6},
            )
            continue
        cost = float(row["delta_vs_baseline_usd"]) / 1_000
        color = BLUE if cost <= 0 else ORANGE
        left.hlines(index, min(0, cost), max(0, cost), color=color, lw=1.1)
        left.plot(cost, index, marker="o" if cost <= 0 else "s", color=color,
                  markerfacecolor="white" if cost == 0 else color, ms=4.1,
                  markeredgewidth=0.8, ls="none")

    panel(right, "b", "Turnaround feasibility")
    tested = [(0, 5, "turn_p5"), (0, 15, "turn_p15")]
    tested.extend((n, 15, f"turn_p15_extra{n}") for n in range(1, 5))
    for feasible, marker, color, label in [
        (False, "x", ORANGE, "Infeasible"), (True, "o", BLUE, "Feasible"),
    ]:
        points = [(n, minutes) for n, minutes, key in tested
                  if scenario_feasible(scenarios[key]) == feasible]
        right.plot(*zip(*points), marker=marker, color=color, ms=5.3,
                   markeredgewidth=1, markerfacecolor="white", ls="none", label=label)
    right.set(
        xlim=(-0.42, 4.55), ylim=(1, 22), xticks=np.arange(5), yticks=[5, 15],
        xlabel="Extra aircraft per type", ylabel="Extra turnaround (min)",
    )
    right.annotate("12 total", (4, 15), xytext=(0, -11), textcoords="offset points",
                   ha="center", va="top", fontsize=8.5)
    right.legend(loc="upper left", ncol=2, columnspacing=0.95,
                 handletextpad=0.3, borderpad=0.25)
    right.text(0.5, -0.31, "Blank cells were not tested.", transform=right.transAxes,
               ha="center", fontsize=8.5, color=GRAY)
    grid(right, "both")
    return fig


def monte_carlo(simulations, summary):
    fixed = np.array([float(row["fixed_plan_cost"]) for row in simulations]) / 1e6
    reoptimized = np.array([float(row["reopt_cost"]) for row in simulations]) / 1e6
    spill = np.array([float(row["fixed_plan_spill_pax"]) for row in simulations])
    baseline = summary["deterministic_cost"] / 1e6
    fig, (left, right) = plt.subplots(1, 2, figsize=(6.65, 2.40), sharey=True)
    fig.subplots_adjust(left=0.095, right=0.985, top=0.86, bottom=0.22, wspace=0.20)
    bins = np.histogram_bin_edges(np.concatenate((fixed, reoptimized)), bins=27)

    panel(left, "a", "Daily total cost")
    left.hist(fixed, bins=bins, color=FILL, edgecolor="#536676", linewidth=0.45,
              label="Fixed plan")
    left.hist(reoptimized, bins=bins, histtype="step", color=BLUE, lw=1.15,
              label="Re-optimized")
    left.axvline(baseline, color=INK, linestyle="--", lw=0.85, label="Deterministic baseline")
    left.set_ylabel("Simulated days")
    left.set_xlabel("Daily cost (USD million)")
    left.set_xticks([3.3, 3.4, 3.5, 3.6, 3.7, 3.8])
    left.legend(loc="upper right", handletextpad=0.45, borderpad=0.25)

    panel(right, "b", "Passenger spill under the fixed plan")
    right.hist(spill, bins=24, color=FILL, edgecolor="#536676", linewidth=0.45)
    median = np.median(spill)
    right.axvline(median, linestyle="--", color=INK, lw=0.85, label=f"Median: {median:,.0f}")
    right.set_xlabel("Passengers above capacity")
    right.xaxis.set_major_locator(MaxNLocator(5))
    right.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    right.legend(loc="upper right", handletextpad=0.45, borderpad=0.25)
    left.set_ylim(0, 1.24 * left.get_ylim()[1])
    left.yaxis.set_major_locator(MaxNLocator(5, integer=True))
    for ax in (left, right):
        grid(ax, "y")
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--whatifs", type=Path, default=ROOT / "data" / "whatif_results.csv",
                        help="Path to whatif_results.csv.")
    parser.add_argument("--monte-carlo", type=Path, default=ROOT / "data",
                        help="Folder containing mc_scenarios.csv and mc_summary.json.")
    parser.add_argument("--out", type=Path, default=ROOT / "three-figures")
    args = parser.parse_args()
    scenarios = {row["scenario"]: row for row in read_csv(args.whatifs)}
    simulations = read_csv(args.monte_carlo / "mc_scenarios.csv")
    summary = json.loads((args.monte_carlo / "mc_summary.json").read_text(encoding="utf-8"))
    if not simulations or len(simulations) != summary["n"]:
        raise ValueError("Monte Carlo sample count does not match the summary.")
    args.out.mkdir(exist_ok=True, parents=True)
    with plt.rc_context(STYLE):
        figures = {
            "01-Sensitivity": sensitivity(scenarios),
            "02-What-If": what_if(scenarios),
            "03-Monte-Carlo": monte_carlo(simulations, summary),
        }
        for name, figure in figures.items():
            figure.savefig(args.out / f"{name}.pdf")
            figure.savefig(args.out / f"{name}.png", dpi=400)
            plt.close(figure)
    print(f"Three PNGs and three PDFs saved to {args.out}")


if __name__ == "__main__":
    main()
