# Hawaiian Airlines Fleet Assignment

This IEOR 4004 case study uses a cyclic fleet-assignment MILP to assign Boeing 717, Airbus A321neo, and Airbus A330 aircraft to 204 flights on October 16, 2024. The objective is the sum of aircraft operating cost and a penalty for estimated demand above assigned capacity. The analyses compare the network solution with historical assignments, a flight-by-flight benchmark, and alternative demand, cost, fleet, and turnaround assumptions.

## Quick start

Use Python 3.12 and a working Gurobi license. From a terminal, clone the repository and enter the model folder.

```bash
git clone https://github.com/ck3393/4004-Optimization.git
cd 4004-Optimization/HA_Gurobi_No787_Phi120/HA_Gurobi_No787
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, create and activate the environment with `py -3.12 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`, then run the same pip and Python commands. [requirements.txt](HA_Gurobi_No787_Phi120/HA_Gurobi_No787/requirements.txt) includes Matplotlib for the plots.

Run the baseline from the model folder. Use a new or empty directory for each run.

```bash
python run_model.py --output results/m6-baseline
```

Start with `results/m6-baseline/run_summary.json` for solver status, MIP gap, and validation. Open `gurobi_results.xlsx` for flight assignments, ground inventory, aircraft parameters, and the demand-rule audit. To check and export model inputs without a solver license, run `python run_model.py --validate-only --output results/m6-input-check`.

## Inputs and model assumptions

| Input | Contents |
| --- | --- |
| [`data/on_time.xlsx`](HA_Gurobi_No787_Phi120/HA_Gurobi_No787/data/on_time.xlsx) | BTS On-Time records for Hawaiian Airlines on October 16, 2024. |
| [`data/t100.xlsx`](HA_Gurobi_No787_Phi120/HA_Gurobi_No787/data/t100.xlsx) | BTS T-100 domestic passenger, seat, departure, and airborne-time totals for October 2024. |
| [`data/costs.xlsx`](HA_Gurobi_No787_Phi120/HA_Gurobi_No787/data/costs.xlsx) | Processed Q4 2024 Form 41 P-5.2 aircraft expense and airborne-hour totals. |

The baseline multiplies historical passengers per departure by 1.20 on directional routes with a historical load factor strictly greater than 80%. Other routes use the historical mean. Eligibility comes from the aircraft types Hawaiian historically flew on each route. The model excludes the 787 and the two flights with no eligible type among the remaining aircraft. See [model assumptions](HA_Gurobi_No787_Phi120/HA_Gurobi_No787/ASSUMPTIONS.md) and [baseline settings](HA_Gurobi_No787_Phi120/HA_Gurobi_No787/primary_assumptions.json).

The spill penalty uses historical operating cost per carried passenger as a proxy for lost passenger value. Hourly aircraft costs use total aircraft operating expense divided by airborne hours. Form 41 P-5.2 total expenses reflect fixed items such as depreciation and rentals, so a fleet scenario's objective change and a quote for a new lease use different cost bases. [FAA cost categories, Table 4-3](https://www.faa.gov/sites/faa.gov/files/regulations_policies/policy_guidance/benefit_cost/econ-value-section-4-op-costs.pdf#page=5)

## Milestone 5 analyses

Use the solved baseline from the quick start. Run the following commands from `HA_Gurobi_No787_Phi120/HA_Gurobi_No787/` with the same Python environment active.

### 1. Validate the baseline and reproduce the flight-by-flight comparison

```bash
python analysis/baseline_metrics.py results/m6-baseline --out results/m6-analysis
python analysis/validation_vs_actual.py results/m6-baseline --out results/m6-analysis
python analysis/published_metrics.py results/m6-baseline --out results/m6-analysis
python analysis/flight_by_flight.py results/m6-baseline --out results/m6-analysis
```

The flight-by-flight benchmark chooses the least expensive eligible type for each flight, including its spill penalty. Check `flight_by_flight.json` for the resulting cost lower bound and airport/type imbalances.

### 2. Run deterministic what-if scenarios

```bash
python analysis/run_whatifs.py results/m6-baseline --out results/m6-analysis/whatifs
```

This runs the demand, fleet-size, fleet-renewal, spill-value, turnaround, and hourly-cost scenarios. The full procedure tests equal additions of each aircraft type for the 15-minute turnaround scenario until the first feasible case. To rerun only the spill-value scenarios, use a separate output directory.

```bash
python analysis/run_whatifs.py results/m6-baseline --only spill_x0.5 spill_x2.0 --out results/m6-spill-value
```

### 3. Run the Monte Carlo analysis

```bash
python analysis/monte_carlo.py results/m6-baseline --n 500 --cv 0.20 --seed 4004 --out results/m6-analysis/montecarlo
```

The script samples one demand multiplier per directional route and simulated day. It compares the same fixed baseline schedule with a new optimization using that day's demand. Every flight on a route shares the route's multiplier.

### 4. Generate the report figures

```bash
python ../../review/plot_three_figures.py --whatifs results/m6-analysis/whatifs/whatif_results.csv --monte-carlo results/m6-analysis/montecarlo --out results/m6-analysis/figures
```

The script writes the three figures in the final report layout as PNG and vector PDF. To redraw the figures from the committed data, run `python review/plot_three_figures.py` from the repository root with Matplotlib installed. This plotting step can run without Gurobi. The [review package](review/README.md) links to the archived results and the exact versions of [Figure 1](review/three-figures/01-Sensitivity.pdf), [Figure 2](review/three-figures/02-What-If.pdf), and [Figure 3](review/three-figures/03-Monte-Carlo.pdf) used in the final report.

## Expected outputs

| Check | Output | Reference result |
| --- | --- | --- |
| Baseline | `run_summary.json`, `gurobi_results.xlsx`, `eligible_aircraft.csv` | 204 flights, approximately USD 3,361,858/day, and about 820 passengers above assigned capacity. |
| Historical comparison | `validation_vs_actual_summary.json`, `validation_vs_actual_flights.csv` | 192 of 202 comparable aircraft types match. |
| Flight-by-flight benchmark | `flight_by_flight.json` | Approximately USD 3,154,190/day with an airport/type imbalance. |
| Deterministic scenarios | `whatifs/whatif_results.csv` | 23 scenarios, including 15 optimal and 8 infeasible under the baseline inputs. |
| Monte Carlo | `montecarlo/mc_scenarios.csv`, `montecarlo/mc_summary.json` | 500 draws, fixed plan averages about USD 3.525M/day, and re-optimization saves about USD 1,324/day on average. |
| Figures | `figures/01-Sensitivity.pdf`, `02-What-If.pdf`, `03-Monte-Carlo.pdf` and corresponding PNGs | Demand and cost sensitivity, fleet and turnaround scenarios, and distributions of simulated costs and spill. |

Gurobi can return different assignments at the same optimal cost. Compare total cost, spill, and solver status before comparing counts of individual flight changes. If a scenario errors, inspect its `run_summary.json` and `gurobi.log` where available. For proven infeasibility, look for `infeasibility.ilp`.

## Code map and tests

| Location | Responsibility |
| --- | --- |
| `prepare_data.py` | Read the three workbooks and build the prepared inputs and audits. |
| `run_model.py` | Apply scenario settings, export effective inputs, and run the optimizer. |
| `gurobi_model.py`, `compact_model.py` | Build the full and compact cyclic models and validate solutions. |
| `analysis/` | Reproduce the baseline checks, network benchmark, what-if scenarios, and Monte Carlo analysis. |
| `review/` | Rebuild figures and browse the archived results. |

Run `python -m unittest discover -v` from the model folder. The solver tests require a Gurobi license. The project was verified with Python 3.12 and Gurobi 13.0.3.
