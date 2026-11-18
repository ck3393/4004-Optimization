"""Read solved baseline artifacts shared by the Milestone 5 analyses."""

import csv
import json
from pathlib import Path

TYPE_NAME = {"608": "717", "696": "A330", "721": "A321neo"}
TYPES = tuple(TYPE_NAME)
INTER_ISLAND = frozenset({"HNL", "OGG", "KOA", "LIH", "ITO", "MKK", "LNY"})


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def load_baseline(run_dir):
    """Return assignments in solver order, indexed flight data, and effective parameters."""
    run_dir = Path(run_dir)
    summary = json.loads((run_dir / "run_summary.json").read_text(encoding="utf-8"))
    if not summary.get("validation", {}).get("passed"):
        raise ValueError(f"{run_dir} must contain a solved and validated baseline.")
    flights = read_csv(run_dir / "assignments.csv")
    flight_parameters = {
        row["flight_id"]: row
        for row in read_csv(run_dir / "calculated_flight_parameters.csv")
    }
    effective = json.loads((run_dir / "effective_parameters.json").read_text(encoding="utf-8"))
    aircraft = {
        row["aircraft_type_BTS_code"]: row
        for row in read_csv(run_dir / "effective_aircraft_parameters.csv")
    }
    if not flights or {flight["flight_id"] for flight in flights} != flight_parameters.keys():
        raise ValueError(f"Inconsistent flight IDs in baseline outputs under {run_dir}.")
    return flights, flight_parameters, effective, aircraft


def seats_and_cost(aircraft):
    """Read seat capacity and hourly operating cost for each eligible type."""
    return (
        {code: float(row["capacity"]) for code, row in aircraft.items()},
        {code: float(row["cost_per_hour"]) for code, row in aircraft.items()},
    )


def flight_cost(flight, aircraft_type, seats, hourly_cost):
    """Return operating cost, spill cost, and spilled passengers for a flight."""
    spill = max(0.0, float(flight["demand"]) - seats[aircraft_type])
    return (
        hourly_cost[aircraft_type] * float(flight["airborne_hours"]),
        spill * float(flight["spill_penalty_usd"]),
        spill,
    )


def is_inter_island(flight):
    return flight["origin"] in INTER_ISLAND and flight["dest"] in INTER_ISLAND
