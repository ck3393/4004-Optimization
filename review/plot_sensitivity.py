"""Regenerate the review's PNG and vector PDF sensitivity charts."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.ticker import FuncFormatter, MaxNLocator


INK = "#12283a"
MUTED = "#506271"
GRID = "#d7e0e4"
TEAL = "#00685e"
AMBER = "#a34a24"
OPTIMAL = "OPTIMAL_WITHIN_CONFIGURED_TOLERANCE"

STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titleweight": "bold",
    "axes.labelcolor": INK,
    "xtick.color": MUTED,
    "ytick.color": INK,
    "text.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.spines.bottom": False,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "pdf.fonttype": 42,
}


def daily_change(value):
    if abs(value) < 0.05:
        return "$0"
    sign = "−" if value < 0 else "+"
    return f"{sign}${abs(value):,.1f}k"


def status_label(row):
    if row["status"] == OPTIMAL:
        return "Feasible"
    return row["status"].replace("_", " ").capitalize()


def demand_figure(cases):
    demand = sorted(
        (float(name.removeprefix("demand_")), row)
        for name, row in cases.items() if name.startswith("demand_")
    )
    multipliers = [factor for factor, _ in demand]
    total_cost = [float(row["objective_usd"]) / 1_000_000 for _, row in demand]
    spilled = [float(row["spilled_pax"]) for _, row in demand]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2), layout="constrained")
    fig.suptitle("Uniform demand sensitivity", fontsize=17, fontweight="bold")
    panels = (
        (axes[0], total_cost, "Daily total cost", INK, "${:,.2f}M"),
        (axes[1], spilled, "Passengers above assigned capacity", TEAL, "{:,.0f}"),
    )
    for ax, values, title, color, number_format in panels:
        ax.set_title(title, loc="left", pad=12)
        ax.plot(multipliers, values, color=color, linewidth=2.4, marker="o", markersize=5)
        for factor, value in zip(multipliers, values):
            rising_point = factor < multipliers[-1] and value > values[0]
            ax.annotate(
                number_format.format(value), (factor, value),
                xytext=(8, -2) if rising_point else (0, 9), textcoords="offset points",
                ha="left" if rising_point else "center", va="center", fontsize=9, color=color,
            )
        ax.set_xticks(multipliers, [f"{factor:.2f}×" for factor in multipliers])
        ax.set_xlabel("Demand multiplier")
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _, fmt=number_format: fmt.format(value)))
        ax.tick_params(length=0, pad=6)
        ax.grid(axis="y")
        ax.margins(x=0.13, y=0.18)
    return fig


def change_bars(ax, rows, labels):
    """Show feasible cost changes and label other outcomes without a cost."""
    values = [
        float(row["delta_vs_baseline_usd"]) / 1_000
        for row in rows if row["status"] == OPTIMAL
    ]
    lower = min(0, *values)
    upper = max(0, *values)
    padding = (upper - lower) * 0.24 or 1
    ax.set_xlim(lower - padding, upper + padding)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(len(labels) - 0.5, -0.5)
    ax.axvline(0, color=MUTED, linewidth=0.9, zorder=1)
    ax.grid(axis="x")
    ax.tick_params(length=0, pad=7)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_xlabel("Daily cost change vs. baseline (USD thousands)")
    for index, row in enumerate(rows):
        if row["status"] != OPTIMAL:
            ax.text(
                0.98, index, status_label(row), transform=ax.get_yaxis_transform(),
                ha="right", va="center", color=AMBER, fontweight="bold", fontsize=9,
            )
            continue
        value = float(row["delta_vs_baseline_usd"]) / 1_000
        color = TEAL if value < 0 else AMBER if value > 0 else MUTED
        if value == 0:
            ax.plot(0, index, "o", color=color, markerfacecolor="white", markersize=5)
        else:
            ax.barh(index, value, height=0.53, color=color)
        ax.annotate(
            daily_change(value), (value, index), xytext=(-5 if value < 0 else 5, 0),
            textcoords="offset points", ha="right" if value < 0 else "left",
            va="center", color=color, fontsize=9, fontweight="bold",
        )


def fleet_figure(cases):
    labels_and_names = [
        ("717 +1", "fleet_608_p1"), ("717 −1", "fleet_608_m1"),
        ("A321neo +1", "fleet_721_p1"), ("A321neo −1", "fleet_721_m1"),
        ("A330 +1", "fleet_696_p1"), ("A330 −1", "fleet_696_m1"),
        ("Replace 2 717s with A321neos", "renewal_2"),
        ("Replace 4 717s with A321neos", "renewal_4"),
    ]
    fig, ax = plt.subplots(figsize=(9, 4.2), layout="constrained")
    fig.suptitle("Fleet size and renewal sensitivity", fontsize=17, fontweight="bold")
    change_bars(ax, [cases[name] for _, name in labels_and_names], [label for label, _ in labels_and_names])
    return fig


def stress_figure(cases):
    fig, (cost, turn) = plt.subplots(
        1, 2, figsize=(9, 4.2), layout="constrained", width_ratios=(1.25, 1),
    )
    fig.suptitle("Sensitivity to operating stress", fontsize=17, fontweight="bold")
    cost.set_title("Costs and spill penalties", loc="left", pad=12)
    change_bars(
        cost,
        [cases[name] for name in ("spill_x0.5", "spill_x2.0", "cost_all_x1.10", "cost_all_x1.20")],
        ["Spill value ×0.5", "Spill value ×2", "Hourly cost +10%", "Hourly cost +20%"],
    )
    turn.set_title("Turnaround feasibility", loc="left", pad=12)
    probes = [
        ("+5 min, current fleet", cases["turn_p5"]),
        ("+15 min, current fleet", cases["turn_p15"]),
    ]
    extra_aircraft = sorted(
        (int(name.removeprefix("turn_p15_extra")), row)
        for name, row in cases.items() if name.startswith("turn_p15_extra")
    )
    probes.extend((f"+15 min, +{count} per type", row) for count, row in extra_aircraft)
    turn.set_xlim(0, 1)
    turn.set_ylim(len(probes) - 0.5, -0.5)
    turn.set_xticks([])
    turn.set_yticks([])
    for index, (label, row) in enumerate(probes):
        turn.axhline(index + 0.5, color=GRID, linewidth=0.8)
        status = status_label(row)
        turn.text(0.02, index, label, va="center", fontsize=9)
        turn.text(
            0.98, index, status, ha="right", va="center", fontsize=9,
            fontweight="bold", color=TEAL if status == "Feasible" else AMBER,
        )
    return fig


def build(review_dir):
    with (review_dir / "data" / "whatif_results.csv").open(encoding="utf-8", newline="") as stream:
        cases = {row["scenario"]: row for row in csv.DictReader(stream)}
    charts = (
        ("demand_sensitivity", demand_figure),
        ("fleet_sensitivity", fleet_figure),
        ("stress_sensitivity", stress_figure),
    )
    figure_dir = review_dir / "figures"
    figure_dir.mkdir(exist_ok=True)
    metadata = {"Title": "Milestone 5 Sensitivity Charts", "Subject": "Hawaiian Airlines fleet assignment"}
    with plt.rc_context(STYLE), PdfPages(review_dir / "Sensitivity-Charts.pdf", metadata=metadata) as pdf:
        for name, draw in charts:
            fig = draw(cases)
            fig.get_layout_engine().set(w_pad=0.12, h_pad=0.10)
            fig.savefig(figure_dir / f"{name}.png", dpi=200)
            pdf.savefig(fig)
            plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review_dir", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    build(parser.parse_args().review_dir)
