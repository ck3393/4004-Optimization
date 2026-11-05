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

## How to Read the Data

### 1. Read the Original Excel Files with pandas

Run the following Python code from the project folder above. Relative paths are resolved from the current working directory.

```python
from pathlib import Path
import pandas as pd

data_dir = Path("data")

# Daily flight and departure/arrival time data
on_time = pd.read_excel(data_dir / "on_time.xlsx", sheet_name="HA_OnTime_2024-10-16")
# Monthly route, passenger, seat, and aircraft type data
t100 = pd.read_excel(data_dir / "t100.xlsx", sheet_name="HA_T100_Oct2024")
# Operating cost data by aircraft type
costs = pd.read_excel(data_dir / "costs.xlsx", sheet_name="Aircraft Costs")

for name, frame in {"on_time": on_time, "t100": t100, "costs": costs}.items():
    print(f"\n{name}: {frame.shape[0]} rows, {frame.shape[1]} columns")
    print(frame.columns.tolist())
    print(frame.head())
```

### 2. Prepare the Model Input Data

From the same project folder, run:

```bash
python prepare_data.py --on-time data/on_time.xlsx --t100 data/t100.xlsx --costs data/costs.xlsx --output prepared
```

The script filters, validates, and prepares the data using the existing rules. It writes Excel, CSV, and parameter JSON files to `prepared/` without modifying the original Excel files. Read the prepared data as follows:

```python
import json
from pathlib import Path
import pandas as pd

route_estimates = pd.read_csv("prepared/route_estimates.csv")
parameters = json.loads(Path("prepared/generated_parameters.json").read_text(encoding="utf-8"))
print(route_estimates.head())
print(parameters.keys())
```

## Existing Results

`results/` and `validation/` contain historical results included in the ZIP archive. These results were not regenerated during this import. The original Windows virtual environments and Python caches are excluded from the repository; install dependencies for your own operating system.
