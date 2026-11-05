# 4004-Optimization

Hawaiian Airlines flight and aircraft assignment optimization project. Source code, input data, and existing results are located in `HA_Gurobi_No787_Phi120/HA_Gurobi_No787/`.

## How to Read the Data

### 1. Open the Project Folder and Install the Required Packages

Run these commands from the repository root using Python 3.12:

```bash
cd HA_Gurobi_No787_Phi120/HA_Gurobi_No787
python -m pip install "pandas>=2.2,<3" "openpyxl>=3.1,<4"
```

Reading Excel files does not require a Gurobi license. To run the optimization model, follow the README in the project subdirectory to install all dependencies and configure a valid Gurobi license.

### 2. Read the Original Excel Files with pandas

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

### 3. Prepare the Model Input Data

Stay in the same project folder. This step also requires NumPy, which you can install with `python -m pip install "numpy>=1.26,<3"`:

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
