"""Re-solve the Milestone 5 scenarios against a validated baseline.

Example: python analysis/run_whatifs.py results/baseline_m5
Use --only renewal_2 --out analysis/out/test to run an individual scenario.
"""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from common import read_csv


ROOT = Path(__file__).resolve().parents[1]
OPTIMAL = "OPTIMAL_WITHIN_CONFIGURED_TOLERANCE"
TYPE_COLUMNS = {"608": "flights_717", "696": "flights_a330", "721": "flights_a321neo"}


def build_scenarios(aircraft, penalties, max_extra):
    fleet = {code: int(float(row["fleet"])) for code, row in aircraft.items()}
    turn = {code: int(float(row["turn_minutes"])) for code, row in aircraft.items()}
    cost = {code: float(row["cost_per_hour"]) for code, row in aircraft.items()}
    scenarios = {}

    for factor in (1.00, 1.05, 1.10, 1.20, 1.30):
        scenarios[f"demand_{factor:.2f}"] = ("5.1", {}, factor)

    for code, count in fleet.items():
        for label, change in (("p1", 1), ("m1", -1)):
            scenarios[f"fleet_{code}_{label}"] = (
                "5.2", {"available_fleet": {**fleet, code: count + change}}, None
            )

    for count in (2, 4):
        scenarios[f"renewal_{count}"] = (
            "5.3",
            {"available_fleet": {**fleet, "608": fleet["608"] - count, "721": fleet["721"] + count}},
            None,
        )

    for factor in (0.5, 2.0):
        scenarios[f"spill_x{factor}"] = (
            "5.4", {"route_spill_penalty_estimates": {route: value * factor for route, value in penalties.items()}}, None
        )

    for minutes in (5, 15):
        turns = {code: value + minutes for code, value in turn.items()}
        scenarios[f"turn_p{minutes}"] = ("5.5", {"turnaround_minutes": turns}, None)

    for factor in (1.10, 1.20):
        scenarios[f"cost_all_x{factor:.2f}"] = (
            "5.5", {"cost_per_airborne_hour_overrides": {code: value * factor for code, value in cost.items()}}, None
        )

    for extra in range(1, max_extra + 1):
        scenarios[f"turn_p15_extra{extra}"] = (
            "5.5",
            {
                "turnaround_minutes": {code: value + 15 for code, value in turn.items()},
                "available_fleet": {code: count + extra for code, count in fleet.items()},
            },
            None,
        )
    return scenarios


def validate_baseline(summary, flights, penalties):
    if summary["status"] != OPTIMAL or not summary.get("validation", {}).get("passed"):
        raise ValueError("Use a completed optimal baseline with successful solution validation.")
    for source in ("on_time", "t100", "costs"):
        checksum = hashlib.sha256((ROOT / "data" / f"{source}.xlsx").read_bytes()).hexdigest()
        if checksum != summary["preparation"]["source_sha256"][source]:
            raise ValueError("This analysis requires a baseline made with the bundled Excel workbooks.")
    if not flights or len({row["flight_id"] for row in flights}) != summary["retained_flights"]:
        raise ValueError("Baseline assignments do not match the retained flights in its summary.")
    for row in flights:
        route = f'{row["origin"]}-{row["dest"]}'
        if row["penalty_source"] != "COST_RECOVERY_SPILL_PENALTY_PROXY_NOT_DB1B_FARE" or route not in penalties:
            raise ValueError("Use a baseline with the model's route spill-penalty estimates for all flights.")


def run_scenario(name, scenario, baseline, parameters, baseline_types, out):
    section, override, multiplier = scenario
    directory = out / name
    parameters_file = out / f"{name}.json"
    parameters_file.write_text(json.dumps({**parameters, **override}, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    command = [
        sys.executable, str(ROOT / "run_model.py"), "--output", str(directory),
        "--parameters", str(parameters_file), "--mode", baseline["mode"],
        "--formulation", baseline["formulation"],
    ]
    if multiplier is not None:
        command.extend(["--demand-multiplier", str(multiplier)])

    with (out / f"{name}.log").open("w", encoding="utf-8") as log:
        completed = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=False)

    summary_file = directory / "run_summary.json"
    result = json.loads(summary_file.read_text(encoding="utf-8")) if summary_file.exists() else {}
    objective = result.get("objective_usd")
    delta = None if objective is None else objective - baseline["objective_usd"]
    row = {
        "scenario": name,
        "section": section,
        "status": result.get("status", "NO_RUN_SUMMARY"),
        "exit_code": completed.returncode,
        "mip_gap": result.get("mip_gap"),
        "objective_usd": objective,
        "delta_vs_baseline_usd": delta,
        "delta_per_year_usd": None if delta is None else 365 * delta,
        "opex_usd": result.get("operating_cost_usd"),
        "spill_usd": result.get("spill_cost_usd"),
        "spilled_pax": result.get("model_spilled_passengers"),
        "flights_changed": None,
        "flights_with_spill": None,
        **dict.fromkeys(TYPE_COLUMNS.values()),
    }
    if objective is not None:
        flights = read_csv(directory / "assignments.csv")
        assigned = {item["flight_id"]: item["aircraft_type"] for item in flights}
        if len(flights) != len(assigned) or assigned.keys() != baseline_types.keys():
            raise ValueError(f"{name}: scenario and baseline assignments contain different flight IDs.")
        row["flights_changed"] = sum(assigned[flight] != code for flight, code in baseline_types.items())
        row["flights_with_spill"] = sum(float(item["model_spill_variable"]) > 1e-6 for item in flights)
        counts = Counter(assigned.values())
        row.update({column: counts[code] for code, column in TYPE_COLUMNS.items()})
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "analysis/out/whatifs")
    parser.add_argument("--only", nargs="+", metavar="SCENARIO")
    parser.add_argument("--max-extra-aircraft", default=8, type=int, help="Maximum additional aircraft per type.")
    args = parser.parse_args()
    if args.max_extra_aircraft < 0:
        parser.error("--max-extra-aircraft must be nonnegative.")
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        parser.error(f"Choose a new or empty output directory: {args.out}")

    baseline = json.loads((args.run_dir / "run_summary.json").read_text(encoding="utf-8"))
    parameters = json.loads((args.run_dir / "effective_parameters.json").read_text(encoding="utf-8"))
    aircraft = {
        row["aircraft_type_BTS_code"]: row
        for row in read_csv(args.run_dir / "effective_aircraft_parameters.csv")
    }
    flights = read_csv(args.run_dir / "assignments.csv")
    penalties = parameters["route_spill_penalty_estimates"]
    validate_baseline(baseline, flights, penalties)
    baseline_types = {row["flight_id"]: row["aircraft_type"] for row in flights}
    scenarios = build_scenarios(aircraft, penalties, args.max_extra_aircraft)
    names = list(dict.fromkeys(args.only)) if args.only else list(scenarios)
    unknown = set(names) - scenarios.keys()
    if unknown:
        parser.error(f"Unknown scenarios {sorted(unknown)}. Available scenarios: {', '.join(scenarios)}")

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    all_conclusive = True
    with (out / "whatif_results.csv").open("w", encoding="utf-8", newline="") as table:
        writer = None
        for name in names:
            row = run_scenario(name, scenarios[name], baseline, parameters, baseline_types, out)
            if writer is None:
                writer = csv.DictWriter(table, fieldnames=row, lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            table.flush()
            status = row["status"]
            print(f"{name:<22} {status:<38} objective={row['objective_usd']}", flush=True)
            all_conclusive &= (status, row["exit_code"]) in {(OPTIMAL, 0), ("INFEASIBLE", 3)}
            if not args.only and name.startswith("turn_p15_extra") and row["objective_usd"] is not None:
                break

    print(f"Results: {out / 'whatif_results.csv'}")
    return 0 if all_conclusive else 1


if __name__ == "__main__":
    sys.exit(main())
