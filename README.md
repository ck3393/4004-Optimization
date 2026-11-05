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
