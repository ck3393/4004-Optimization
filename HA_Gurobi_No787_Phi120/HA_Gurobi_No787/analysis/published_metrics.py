"""Calculate distance-weighted load factors and operating cost per seat-mile."""

import argparse
import json
from pathlib import Path

from common import is_inter_island, load_baseline


def metrics(flights, flight_parameters):
    seat_miles = 0.0
    passenger_miles = 0.0
    operating_cost = 0.0
    for flight in flights:
        distance = float(flight_parameters[flight["flight_id"]]["Distance_miles"])
        seats = float(flight["capacity"])
        # Use historical demand for comparability with published load factors.
        passengers = min(seats, float(flight["historical_passengers_per_departure"]))
        seat_miles += seats * distance
        passenger_miles += passengers * distance
        operating_cost += float(flight["operating_cost_usd"])
    return dict(
        flights=len(flights),
        seat_miles=seat_miles,
        passenger_miles=passenger_miles,
        operating_cost_usd=operating_cost,
        load_factor=passenger_miles / seat_miles if seat_miles else None,
        cost_per_seat_mile_cents=100 * operating_cost / seat_miles if seat_miles else None,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--out", type=Path, default=Path("analysis/out"))
    args = parser.parse_args()

    flights, flight_parameters, _, _ = load_baseline(args.run_dir)
    results = dict(
        system=metrics(flights, flight_parameters),
        mainland=metrics([flight for flight in flights if not is_inter_island(flight)], flight_parameters),
        inter_island=metrics([flight for flight in flights if is_inter_island(flight)], flight_parameters),
    )
    args.out.mkdir(parents=True, exist_ok=True)
    result = json.dumps(results, indent=2, allow_nan=False)
    (args.out / "published_metrics.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
