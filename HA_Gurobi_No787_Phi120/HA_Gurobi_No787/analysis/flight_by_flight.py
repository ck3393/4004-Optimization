"""Compare the network plan with the cheapest eligible aircraft on each flight."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re

from common import TYPE_NAME, flight_cost, load_baseline, read_csv, seats_and_cost


def legacy_eligible_types(model_path, flights):
    """Recover eligibility in runs created before the eligibility CSV was exported."""
    model = model_path.read_text(encoding="utf-8")
    eligible = defaultdict(set)
    for index, aircraft_type in re.findall(r"x\[(\d+),(\d+)\]", model):
        eligible[int(index)].add(aircraft_type)

    demand = {
        int(index): float(rhs)
        for index, rhs in re.findall(
            r"^\s*spill_(\d+):[^:]*?>=\s*([-+0-9.eE]+)\s*$", model, re.MULTILINE
        )
    }
    indices = set(range(len(flights)))
    if set(eligible) != indices or set(demand) != indices:
        raise ValueError("The model LP and assignments.csv cover different flight indices.")

    for index, flight in enumerate(flights):
        if flight["aircraft_type"] not in eligible[index] or not math.isclose(
            demand[index], float(flight["demand"]), rel_tol=0, abs_tol=1e-6
        ):
            raise ValueError(f"The model LP does not match assignments.csv at flight {index}.")
    return {flight["flight_id"]: eligible[i] for i, flight in enumerate(flights)}


def load_eligibility(run_dir, flights, flight_parameters):
    path = run_dir / "eligible_aircraft.csv"
    if not path.is_file():
        if list(flight_parameters) != [flight["flight_id"] for flight in flights]:
            raise ValueError("The legacy LP requires assignments in calculated flight order.")
        return legacy_eligible_types(run_dir / "model.lp", flights)

    eligible = defaultdict(set)
    for row in read_csv(path):
        eligible[row["flight_id"]].add(row["aircraft_type"])
    if eligible.keys() != {flight["flight_id"] for flight in flights}:
        raise ValueError("Eligibility and assignments cover different flight IDs.")
    for flight in flights:
        options = eligible[flight["flight_id"]]
        if flight["aircraft_type"] not in options or options - TYPE_NAME.keys():
            raise ValueError(f"Invalid eligibility for flight {flight['flight_id']}.")
    return eligible


def compare(run_dir):
    flights, parameters, _, aircraft = load_baseline(run_dir)
    seats, hourly_costs = seats_and_cost(aircraft)
    eligible = load_eligibility(run_dir, flights, parameters)

    flights_by_type = Counter()
    balance = Counter()
    operating_cost = spill_cost = 0.0
    for flight in flights:
        costs = {
            code: flight_cost(flight, code, seats, hourly_costs)
            for code in eligible[flight["flight_id"]]
        }
        chosen_type = min(costs, key=lambda code: (sum(costs[code][:2]), code))
        operating, spill, _ = costs[chosen_type]
        operating_cost += operating
        spill_cost += spill
        flights_by_type[TYPE_NAME[chosen_type]] += 1
        balance[flight["dest"], chosen_type] += 1
        balance[flight["origin"], chosen_type] -= 1

    imbalance = {
        f"{airport}/{TYPE_NAME[code]}": count
        for (airport, code), count in sorted(balance.items())
        if count
    }
    total = operating_cost + spill_cost
    network_total = math.fsum(float(flight["total_cost_usd"]) for flight in flights)
    return {
        "naive_total_usd": total,
        "naive_opex_usd": operating_cost,
        "naive_spill_usd": spill_cost,
        "network_total_usd": network_total,
        "naive_vs_network_pct": (total - network_total) / network_total,
        "flights_by_type": dict(flights_by_type),
        "balanced": not imbalance,
        "imbalance_end_minus_start": imbalance,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--out", type=Path, default=Path("analysis/out"))
    args = parser.parse_args()
    summary = compare(args.run_dir)
    args.out.mkdir(parents=True, exist_ok=True)
    result = json.dumps(summary, indent=2, allow_nan=False)
    (args.out / "flight_by_flight.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
