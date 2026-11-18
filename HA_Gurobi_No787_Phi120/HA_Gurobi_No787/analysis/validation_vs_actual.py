"""Compare optimized aircraft choices with types inferred from observed tail numbers."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from common import TYPE_NAME, flight_cost, is_inter_island, load_baseline, read_csv, seats_and_cost


def compare_assignments(run_dir):
    flights, flight_parameters, _, aircraft = load_baseline(run_dir)
    seats, costs = seats_and_cost(aircraft)
    observed_types = {
        row["tail_number"]: row["inferred_type"]
        for row in read_csv(run_dir / "prepared" / "tail_type_estimates.csv")
    }
    compared = []
    skipped = []
    for flight in flights:
        flight_id = flight["flight_id"]
        tail = flight_parameters[flight_id]["tail_number"]
        actual = observed_types.get(tail)
        if actual not in seats:
            skipped.append(dict(flight_id=flight_id, tail=tail, inferred_type=actual or None))
            continue
        model = flight["aircraft_type"]
        actual_operating, actual_spill, _ = flight_cost(flight, actual, seats, costs)
        model_operating, model_spill, _ = flight_cost(flight, model, seats, costs)
        compared.append(dict(
            flight_id=flight_id,
            origin=flight["origin"],
            dest=flight["dest"],
            tail=tail,
            actual_type=actual,
            model_type=model,
            match=actual == model,
            inter_island=is_inter_island(flight),
            actual_cost=actual_operating + actual_spill,
            model_cost=model_operating + model_spill,
        ))
    if not compared:
        raise ValueError("No assigned flights have an inferred tail type included in the model.")

    differences = [row for row in compared if not row["match"]]
    changes = Counter(
        f"{TYPE_NAME[row['actual_type']]}->{TYPE_NAME[row['model_type']]}"
        for row in differences
    )
    actual_cost = sum(row["actual_cost"] for row in compared)
    model_cost = sum(row["model_cost"] for row in compared)
    saving = actual_cost - model_cost
    matches = len(compared) - len(differences)
    summary = dict(
        flights_compared=len(compared),
        flights_skipped=len(skipped),
        skipped_flights=skipped,
        matches=matches,
        match_share=matches / len(compared),
        actual_cost_usd=actual_cost,
        optimal_cost_usd=model_cost,
        saving_usd_per_day=saving,
        saving_pct=saving / actual_cost,
        saving_usd_per_year=saving * 365,
        differences=dict(changes),
        differences_all_inter_island=all(row["inter_island"] for row in differences),
    )
    return summary, compared


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--out", type=Path, default=Path("analysis/out"))
    args = parser.parse_args()

    summary, compared = compare_assignments(args.run_dir)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "validation_vs_actual_flights.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(compared[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(compared)
    result = json.dumps(summary, indent=2, allow_nan=False)
    (args.out / "validation_vs_actual_summary.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
