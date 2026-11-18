"""Summarize baseline demand, spill, aircraft utilization and hourly costs."""

import argparse
from collections import Counter
import json
from pathlib import Path

from common import TYPE_NAME, is_inter_island, load_baseline, read_csv


def aircraft_used(run_dir, aircraft):
    summary = json.loads((run_dir / "run_summary.json").read_text(encoding="utf-8"))
    fleet_present = summary["validation"]["fleet_present_not_minimum_fleet"]
    min_inventory = {}
    for row in read_csv(run_dir / "ground_inventory.csv"):
        key = row["aircraft_type"], row["airport"]
        inventory = int(row["inventory"])
        min_inventory[key] = min(inventory, min_inventory.get(key, inventory))
    # Subtract inventory that could stay on the ground throughout the cycle.
    idle = Counter()
    for (type_code, _), inventory in min_inventory.items():
        idle[type_code] += inventory
    return {
        TYPE_NAME[type_code]: (
            f"{fleet_present[type_code] - idle[type_code]} of {int(float(row['fleet']))}"
        )
        for type_code, row in aircraft.items()
    }


def largest_spill_routes(flights):
    spill_cost_by_route = Counter()
    demand_by_route = {}
    for flight in flights:
        cost = float(flight["spill_cost_usd"])
        if cost > 1e-6:
            route = f"{flight['origin']}-{flight['dest']}"
            spill_cost_by_route[route] += cost
            demand = float(flight["demand"])
            demand_by_route[route] = max(demand, demand_by_route.get(route, 0))
    return [
        dict(route=route, spill_cost_usd=cost, demand_per_flight=demand_by_route[route])
        for route, cost in spill_cost_by_route.most_common(6)
    ]


def baseline_metrics(run_dir):
    flights, _, _, aircraft = load_baseline(run_dir)
    demand = sum(float(flight["demand"]) for flight in flights)
    spilled_passengers = sum(float(flight["model_spill_variable"]) for flight in flights)
    spill_cost = sum(float(flight["spill_cost_usd"]) for flight in flights)
    inter_island = [flight for flight in flights if is_inter_island(flight)]
    mainland = [flight for flight in flights if not is_inter_island(flight)]
    mainland_spill_cost = sum(float(flight["spill_cost_usd"]) for flight in mainland)
    mainland_spilled_passengers = sum(float(flight["model_spill_variable"]) for flight in mainland)
    type_counts = Counter(TYPE_NAME[flight["aircraft_type"]] for flight in flights)
    a321neo_cost = float(aircraft["721"]["cost_per_hour"])
    a330_cost = float(aircraft["696"]["cost_per_hour"])
    return dict(
        total_demand_pax=demand,
        spilled_pax=spilled_passengers,
        spill_share_of_demand=spilled_passengers / demand if demand else None,
        flights_by_type=dict(type_counts),
        inter_island_flights=len(inter_island),
        inter_island_on_717=sum(flight["aircraft_type"] == "608" for flight in inter_island),
        mainland_share_of_spill_cost=mainland_spill_cost / spill_cost if spill_cost else None,
        mainland_share_of_spilled_pax=(
            mainland_spilled_passengers / spilled_passengers if spilled_passengers else None
        ),
        top_spill_routes=largest_spill_routes(flights),
        aircraft_used=aircraft_used(run_dir, aircraft),
        a321neo_vs_a330_hourly_cost_gap=1 - a321neo_cost / a330_cost,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--out", type=Path, default=Path("analysis/out"))
    args = parser.parse_args()

    results = baseline_metrics(args.run_dir)
    args.out.mkdir(parents=True, exist_ok=True)
    result = json.dumps(results, indent=2, allow_nan=False)
    (args.out / "baseline_metrics.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
