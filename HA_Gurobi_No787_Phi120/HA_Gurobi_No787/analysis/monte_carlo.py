"""Compare the baseline fleet plan with re-optimization under sampled demand.

Each simulated day uses one normal demand multiplier per directional route,
clipped at zero and shared by all flights on that route. Re-optimization
assumes the day's demand is known before aircraft are assigned.

Run from the model directory:
    python analysis/monte_carlo.py results/baseline_m5 --n 500 --seed 4004
"""

import argparse
import csv
import json
import math
from pathlib import Path

import gurobipy as gp
import numpy as np

from common import read_csv


def check_optimal(model, case):
    model.optimize()
    if model.Status != gp.GRB.OPTIMAL or not model.SolCount:
        raise ValueError(f"{case} did not solve to optimality (Gurobi status {model.Status}).")


def load_flight_variables(model, flights):
    """Check the correspondence between assignment rows and the exported LP."""
    spill_rows = {constr.ConstrName: constr for constr in model.getConstrs()
                  if constr.ConstrName.startswith("spill_")}
    if spill_rows.keys() != {f"spill_{i}" for i in range(len(flights))}:
        raise ValueError("The LP and assignments CSV have different flight indices.")

    constraints, assigned, spill = [], [], []
    for i, flight in enumerate(flights):
        row = spill_rows[f"spill_{i}"]
        aircraft = model.getVarByName(f"x[{i},{flight['aircraft_type']}]")
        passenger = model.getVarByName(f"u[{i}]")
        if aircraft is None or passenger is None:
            raise ValueError(f"No matching LP variables for flight {flight['flight_id']} at row {i}.")
        checks = (
            (row.RHS, float(flight["demand"])),
            (model.getCoeff(row, aircraft), float(flight["capacity"])),
            (aircraft.Obj, float(flight["operating_cost_usd"])),
            (passenger.Obj, float(flight["spill_penalty_usd"])),
        )
        if not all(math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-7)
                   for actual, expected in checks):
            raise ValueError(f"LP and assignment values differ for flight {flight['flight_id']} at row {i}.")
        constraints.append(row)
        assigned.append(aircraft)
        spill.append(passenger)
    return constraints, assigned, spill


def simulate(model, flights, baseline_cost, n, cv, seed):
    constraints, assigned, spill = load_flight_variables(model, flights)
    baseline_demand = np.array([row.RHS for row in constraints])
    capacity = np.array([float(flight["capacity"]) for flight in flights])
    penalty = np.array([var.Obj for var in spill])
    operating_cost = sum(float(flight["operating_cost_usd"]) for flight in flights)

    # Fix the recorded assignments for this check. Re-solving the original model
    # without fixing them could return a different, equally good baseline plan.
    original_bounds = model.getAttr("LB", assigned)
    model.setAttr("LB", assigned, [1.0] * len(assigned))
    check_optimal(model, "Fixed baseline plan")
    if not math.isclose(model.ObjVal, baseline_cost, rel_tol=1e-9, abs_tol=1e-5):
        raise ValueError("The recorded baseline assignments do not reproduce the baseline objective.")
    model.setAttr("LB", assigned, original_bounds)

    flight_routes = [(flight["origin"], flight["dest"]) for flight in flights]
    route_indices = {route: i for i, route in enumerate(sorted(set(flight_routes)))}
    route_by_flight = [route_indices[route] for route in flight_routes]
    rng = np.random.default_rng(seed)

    rows = []
    for day in range(n):
        factors = np.maximum(0, rng.normal(1.0, cv, size=len(route_indices)))
        demand = baseline_demand * factors[route_by_flight]
        shortfall = np.maximum(0, demand - capacity)
        fixed_cost = float(operating_cost + shortfall @ penalty)

        model.setAttr("RHS", constraints, demand.tolist())
        check_optimal(model, f"Scenario {day}")
        saving = fixed_cost - model.ObjVal
        if saving < -1e-5:
            raise ValueError(f"Scenario {day}: re-optimized cost exceeds the feasible fixed-plan cost.")
        rows.append({
            "scenario": day,
            "total_demand": float(demand.sum()),
            "fixed_plan_cost": fixed_cost,
            "fixed_plan_spill_pax": float(shortfall.sum()),
            "reopt_cost": model.ObjVal,
            "reopt_spill_pax": sum(model.getAttr("X", spill)),
            "flights_changed": sum(value < 0.5 for value in model.getAttr("X", assigned)),
            "value_of_reopt": max(0.0, saving),
        })
    return rows


def summarize(rows, baseline_cost, cv, seed):
    columns = ("fixed_plan_cost", "reopt_cost", "fixed_plan_spill_pax",
               "reopt_spill_pax", "flights_changed", "value_of_reopt")
    summary = {
        "n": len(rows),
        "cv": cv,
        "seed": seed,
        "demand_sampling": "Independent normal factors by directional route, clipped to zero.",
        "deterministic_cost": baseline_cost,
    }
    for column in columns:
        values = np.array([row[column] for row in rows])
        p5, p50, p95 = map(float, np.percentile(values, [5, 50, 95]))
        summary[column] = dict(mean=float(values.mean()), p5=p5, p50=p50, p95=p95)
    fixed_mean = summary["fixed_plan_cost"]["mean"]
    summary["expected_cost_above_plan_pct"] = (fixed_mean - baseline_cost) / baseline_cost
    summary["share_days_above_plan_by_5pct"] = (
        sum(row["fixed_plan_cost"] > 1.05 * baseline_cost for row in rows) / len(rows)
    )
    summary["value_of_reopt_pct"] = summary["value_of_reopt"]["mean"] / fixed_mean
    return summary


def plot_distributions(out, rows, baseline_cost):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fixed = np.array([row["fixed_plan_cost"] for row in rows]) / 1e6
    reopt = np.array([row["reopt_cost"] for row in rows]) / 1e6
    bins = np.histogram_bin_edges(np.concatenate((fixed, reopt)), bins=40)
    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    ax.hist(fixed, bins=bins, alpha=0.65, label="Baseline plan")
    ax.hist(reopt, bins=bins, histtype="step", linewidth=1.6, label="Re-optimized")
    ax.axvline(baseline_cost / 1e6, color="black", linestyle="--", label="Deterministic baseline")
    ax.set(xlabel="Daily total cost (million USD)", ylabel="Simulated days")
    ax.legend(frameon=False)
    fig.savefig(out / "mc_cost_distribution.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    ax.hist([row["fixed_plan_spill_pax"] for row in rows], bins=40)
    ax.set(xlabel="Daily spilled passengers under the baseline plan", ylabel="Simulated days")
    fig.savefig(out / "mc_spill_distribution.png", dpi=200)
    plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="Directory containing a validated baseline solve.")
    parser.add_argument("--n", type=int, default=500)
    parser.add_argument("--cv", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=4004)
    parser.add_argument("--out", type=Path, default=Path("analysis/out/montecarlo"))
    args = parser.parse_args(argv)
    if args.n < 1 or not math.isfinite(args.cv) or args.cv < 0 or args.seed < 0:
        parser.error("--n must be positive and --cv and --seed must be finite and nonnegative.")
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        parser.error("Choose a new or empty --out directory.")

    try:
        run = json.loads((args.run_dir / "run_summary.json").read_text())
        if run.get("gurobi_status") != gp.GRB.OPTIMAL or not run.get("validation", {}).get("passed"):
            raise ValueError("Use a baseline run with an optimal solution that passed validation.")
        baseline_cost = float(run["objective_usd"])
        if not math.isfinite(baseline_cost) or baseline_cost <= 0:
            raise ValueError("The baseline objective must be finite and positive.")
        flights = read_csv(args.run_dir / "assignments.csv")
        parameters = read_csv(args.run_dir / "calculated_flight_parameters.csv")
        flight_keys = [(row["flight_id"], row["origin"], row["dest"]) for row in flights]
        if not flight_keys or flight_keys != [
            (row["flight_id"], row["origin"], row["dest"]) for row in parameters
        ]:
            raise ValueError("Assignment rows and calculated flight parameter rows do not match.")

        with gp.Env(params={"OutputFlag": 0}) as env, gp.read(str(args.run_dir / "model.lp"), env=env) as model:
            model.Params.Threads = 1
            model.Params.MIPGap = 0.0
            rows = simulate(model, flights, baseline_cost, args.n, args.cv, args.seed)
        summary = summarize(rows, baseline_cost, args.cv, args.seed)

        args.out.mkdir(parents=True, exist_ok=True)
        plot_distributions(args.out, rows, baseline_cost)
        with (args.out / "mc_scenarios.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        (args.out / "mc_summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    except (ValueError, OSError, KeyError, gp.GurobiError) as exc:
        parser.exit(1, f"Monte Carlo analysis failed: {exc}\n")

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
