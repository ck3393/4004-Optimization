"""Draw the Milestone 5 fleet and turnaround what-if analysis."""

from plot_sensitivity import AMBER, GRID, INK, MUTED, OPTIMAL, STYLE, TEAL, change_bars, plt, status_label


FLEET_CASES = (
    ("717 +1", "fleet_608_p1"),
    ("717 −1", "fleet_608_m1"),
    ("A321neo +1", "fleet_721_p1"),
    ("A321neo −1", "fleet_721_m1"),
    ("A330 +1", "fleet_696_p1"),
    ("A330 −1", "fleet_696_m1"),
    ("2 717s → 2 A321neos", "renewal_2"),
    ("4 717s → 4 A321neos", "renewal_4"),
)


def plot_what_if(scenarios):
    """Return a Figure from what-if CSV rows keyed by their scenario names."""
    turnaround = [
        ("+5 min, existing fleet", scenarios["turn_p5"]),
        ("+15 min, existing fleet", scenarios["turn_p15"]),
    ]
    increments = sorted(
        (int(name.removeprefix("turn_p15_extra")), row)
        for name, row in scenarios.items() if name.startswith("turn_p15_extra")
    )
    turnaround.extend((f"+15 min, +{count} per type", row) for count, row in increments)

    with plt.rc_context(STYLE):
        fig = plt.figure(figsize=(10.8, 5.0))
        fig.text(0.045, 0.911, "Fleet choices and turnaround limits", fontsize=21, weight="bold")
        fig.text(
            0.045, 0.852, "What-if analysis · Hawaiian Airlines fleet assignment",
            fontsize=11.5, color=MUTED,
        )
        fig.text(0.045, 0.756, "Fleet size and renewal", fontsize=15, weight="bold")
        fig.text(0.635, 0.756, "Turnaround feasibility", fontsize=15, weight="bold")
        fig.add_artist(plt.Line2D([0.606, 0.606], [0.215, 0.794], color=GRID, linewidth=0.9))

        changes = fig.add_axes([0.213, 0.238, 0.368, 0.476])
        change_bars(
            changes, [scenarios[name] for _, name in FLEET_CASES],
            [label for label, _ in FLEET_CASES],
        )
        changes.set_xlim(-48, changes.get_xlim()[1])
        changes.tick_params(axis="both", labelsize=11)
        changes.set_xlabel("Daily cost change vs. baseline (USD thousands)", fontsize=10.5, labelpad=7)
        for label in changes.texts:
            label.set_fontsize(10.5)

        status = fig.add_axes([0.635, 0.238, 0.32, 0.476])
        status.set_xlim(0, 1)
        status.set_ylim(len(turnaround) - 0.5, -0.5)
        status.set_axis_off()
        for index, (label, row) in enumerate(turnaround):
            feasible = row["status"] == OPTIMAL
            if feasible:
                status.axhspan(index - 0.5, index + 0.5, color="#e6f3ef", linewidth=0)
            status.axhline(index + 0.5, color=GRID, linewidth=0.8)
            status.text(0.022, index, label, fontsize=11, va="center", color=INK)
            status.text(
                0.98, index, status_label(row), ha="right", va="center",
                fontsize=11, weight="bold", color=TEAL if feasible else AMBER,
            )

        fig.text(
            0.045, 0.065, "Fleet savings are before aircraft acquisition and transition costs.",
            fontsize=10.5, color=MUTED,
        )
    return fig
