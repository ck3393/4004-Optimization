"""Build the offline Milestone 5 dashboard from a completed review run."""

import argparse
import base64
import csv
from html import escape
import json
from pathlib import Path

SECTIONS = {
    "5.1": "Demand",
    "5.2": "Fleet size",
    "5.3": "Fleet renewal",
    "5.4": "Spill value",
    "5.5": "Operating stress",
}


def scenario_label(name):
    if name.startswith("demand_"):
        return f"Demand ×{name.split('_')[-1]}"
    if name.startswith("fleet_"):
        _, code, change = name.split("_")
        aircraft = {"608": "717", "696": "A330", "721": "A321neo"}[code]
        return f"{aircraft} {'+1' if change == 'p1' else '−1'}"
    if name.startswith("renewal_"):
        number = name.split("_")[-1]
        return f"Replace {number} 717s with A321neos"
    if name.startswith("spill_"):
        return f"Spill value ×{name.split('x')[-1]}"
    if name.startswith("cost_all_"):
        return f"Hourly operating cost +{round((float(name.split('x')[-1]) - 1) * 100)}%"
    if name.startswith("turn_p15_extra"):
        return f"Turnaround +15 min with +{name[-1]} per type"
    return f"Turnaround +{name.removeprefix('turn_p')} min"


def scenario_rows(cases):
    rows = []
    for case in cases:
        status = case["status"]
        optimal = status == "OPTIMAL_WITHIN_CONFIGURED_TOLERANCE"
        label = "Optimal" if optimal else status.replace("_", " ").capitalize()
        if optimal:
            cost = f'${float(case["objective_usd"]):,.0f}'
            delta = float(case["delta_vs_baseline_usd"])
            signed = f"${abs(delta):,.0f}"
            difference = f"−{signed}" if delta < -0.005 else f"+{signed}" if delta > 0.005 else "$0"
            changed = case["flights_changed"]
        else:
            cost = difference = changed = "—"
        rows.append(
            f'<tr data-section="{case["section"]}"><th scope="row">{escape(scenario_label(case["scenario"]))}</th>'
            f'<td><span class="status {"ok" if optimal else "other"}">{escape(label)}</span></td>'
            f'<td>{cost}</td><td>{difference}</td><td>{changed}</td></tr>'
        )
    return "\n".join(rows)


def build(folder):
    with (folder / "data" / "whatif_results.csv").open(encoding="utf-8", newline="") as stream:
        cases = list(csv.DictReader(stream))
    baseline = json.loads((folder / "data" / "run_summary.json").read_text(encoding="utf-8"))
    monte = json.loads((folder / "data" / "mc_summary.json").read_text(encoding="utf-8"))
    actual = json.loads((folder / "data" / "validation_vs_actual_summary.json").read_text(encoding="utf-8"))
    lookup = {case["scenario"]: case for case in cases}
    fixed = monte["fixed_plan_cost"]
    valid = sum(case["status"] == "OPTIMAL_WITHIN_CONFIGURED_TOLERANCE" for case in cases)
    infeasible = sum(case["status"] == "INFEASIBLE" for case in cases)
    tabs = "".join(f'<button type="button" data-filter="{key}" aria-pressed="false">{label}</button>'
                   for key, label in SECTIONS.items())
    template = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
    fields = {
        "baseline": f'${baseline["objective_usd"]:,.0f}',
        "matched": f'{actual["matches"]} / {actual["flights_compared"]}',
        "mean": f'${fixed["mean"]:,.0f}',
        "above": f'{monte["expected_cost_above_plan_pct"]:.2%}',
        "saving": f'${monte["value_of_reopt"]["mean"]:,.0f}',
        "saving_pct": f'{monte["value_of_reopt_pct"]:.3%}',
        "low": f'${fixed["p5"]:,.0f}',
        "high": f'${fixed["p95"]:,.0f}',
        "count": str(len(cases)),
        "valid": str(valid),
        "infeasible": str(infeasible),
        "extra_321": f'${-float(lookup["fleet_721_p1"]["delta_vs_baseline_usd"]):,.0f}',
        "renewal": f'${-float(lookup["renewal_2"]["delta_vs_baseline_usd"]):,.0f}',
        "changed": f'{monte["flights_changed"]["p50"]:.0f}',
        "tabs": tabs,
        "rows": scenario_rows(cases),
    }
    for field, value in fields.items():
        template = template.replace(f"@@{field}@@", value)
    # Embed the figures so the HTML can be previewed as a single file.
    figures = {
        "demand_image": "demand_sensitivity.png",
        "fleet_image": "fleet_sensitivity.png",
        "stress_image": "stress_sensitivity.png",
        "cost_image": "mc_cost_distribution.png",
        "spill_image": "mc_spill_distribution.png",
    }
    for key, name in figures.items():
        encoded = base64.b64encode((folder / "figures" / name).read_bytes()).decode("ascii")
        template = template.replace(f"@@{key}@@", f"data:image/png;base64,{encoded}")
    (folder / "index.html").write_text(template, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review_dir", type=Path, help="Folder containing data/ and figures/.")
    build(parser.parse_args().review_dir)
