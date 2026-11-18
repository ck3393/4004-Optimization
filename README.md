# 4004-Optimization

Hawaiian Airlines flight and aircraft assignment optimization project. Source code, input data, and existing results are located in `HA_Gurobi_No787_Phi120/HA_Gurobi_No787/`.

## Quick Start

Open the `HA_Gurobi_No787_Phi120/HA_Gurobi_No787` folder in VS Code, then open **Terminal → New Terminal**. Use Python 3.12 and run:

```bash
python -m pip install -r requirements.txt
python run_model.py
```

The program reads the Excel files in `data/` and saves each run to a new `results/<UTC timestamp>/` folder. Open `gurobi_results.xlsx` in that folder to view the results. Running the optimization requires a valid Gurobi license.

If your terminal starts at the repository root, enter the project folder first:

```bash
cd HA_Gurobi_No787_Phi120/HA_Gurobi_No787
```

For later runs, open the same folder and run `python run_model.py` again.

## Milestone 5 analyses

Open the three report figures in [PNG and vector PDF](review/three-figures/).
The [interpretation and regeneration guide](review/README.md) describes their
inputs and the commands for regenerating them. The saved tables are in
the [review dashboard](review/index.html), and the written results are in the
[filled report](review/Milestone-5-Review.pdf).

From the project folder above, use Bash with the project Python environment
active. Install Matplotlib and generate a solved baseline.

```bash
python -m pip install matplotlib
mkdir -p results
base=$(mktemp -d results/m5-baseline.XXXXXX)
out=$(mktemp -d results/m5-analysis.XXXXXX)
python run_model.py --output "$base"

python analysis/validation_vs_actual.py "$base" --out "$out"
python analysis/published_metrics.py "$base" --out "$out"
python analysis/flight_by_flight.py "$base" --out "$out"
python analysis/baseline_metrics.py "$base" --out "$out"
python analysis/run_whatifs.py "$base" --out "$out/whatifs"
python analysis/monte_carlo.py "$base" --n 500 --cv 0.20 --seed 4004 --out "$out/montecarlo"
python ../../review/plot_three_figures.py --whatifs "$out/whatifs/whatif_results.csv" \
  --monte-carlo "$out/montecarlo" --out "$out/figures"
```

The baseline and scenario solves use the compact formulation. The bundled
Gurobi license was sufficient with Python 3.12 and Gurobi 13.0.3.

- The four baseline scripts write JSON summaries and a flight-level comparison
  with the actual aircraft inferred from tail numbers.
- `whatifs/whatif_results.csv` gives scenario status, daily and annualized
  cost differences, spill, and changes in the aircraft assignment. Equal-cost
  assignments can differ between solves, so compare changes in flight
  assignments alongside operating cost and aircraft mix.
- `montecarlo/mc_summary.json` and `mc_scenarios.csv` compare the fixed baseline
  assignment with re-optimization using realized demand. The two PNG files
  show daily cost and spill distributions. Demand draws are shared within
  each directional route and set to zero if the draw is negative.

The branch includes the summary tables and figures under `analysis/out/`. The
commands above produce fresh outputs under `results/`.
