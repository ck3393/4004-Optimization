# 4004-Optimization

Hawaiian Airlines 航班與機型指派最佳化專案。程式碼、輸入資料與既有結果位於 `HA_Gurobi_No787_Phi120/HA_Gurobi_No787/`。

## 如何讀取資料

### 1. 進入專案資料夾並安裝讀取套件

以下指令從儲存庫根目錄執行，適用於 Python 3.12：

```bash
cd HA_Gurobi_No787_Phi120/HA_Gurobi_No787
python -m pip install "pandas>=2.2,<3" "openpyxl>=3.1,<4"
```

僅讀取 Excel 不需要 Gurobi 授權。要執行最佳化模型，請另依子目錄的 README 安裝完整依賴並設定可用的 Gurobi 授權。

### 2. 使用 pandas 讀取原始 Excel

下列 Python 程式需在上述專案資料夾執行；相對路徑以目前工作目錄為準。

```python
from pathlib import Path
import pandas as pd

data_dir = Path("data")

# 每日航班與起降時間資料
on_time = pd.read_excel(data_dir / "on_time.xlsx", sheet_name="HA_OnTime_2024-10-16")
# 月度航線、旅客數、座位數與機型資料
t100 = pd.read_excel(data_dir / "t100.xlsx", sheet_name="HA_T100_Oct2024")
# 各機型的營運成本資料
costs = pd.read_excel(data_dir / "costs.xlsx", sheet_name="Aircraft Costs")

for name, frame in {"on_time": on_time, "t100": t100, "costs": costs}.items():
    print(f"\n{name}: {frame.shape[0]} 筆資料、{frame.shape[1]} 個欄位")
    print(frame.columns.tolist())
    print(frame.head())
```

### 3. 產生模型使用的整理資料

仍在同一專案資料夾執行。此步驟另外需要 NumPy，可透過 `python -m pip install "numpy>=1.26,<3"` 安裝：

```bash
python prepare_data.py --on-time data/on_time.xlsx --t100 data/t100.xlsx --costs data/costs.xlsx --output prepared
```

程式會依現有規則篩選、檢查及整理資料，並將 Excel、CSV 與參數 JSON 寫入 `prepared/`，不修改原始 Excel。可讀取整理後的資料：

```python
import json
from pathlib import Path
import pandas as pd

route_estimates = pd.read_csv("prepared/route_estimates.csv")
parameters = json.loads(Path("prepared/generated_parameters.json").read_text(encoding="utf-8"))
print(route_estimates.head())
print(parameters.keys())
```

## 既有結果

`results/` 和 `validation/` 保存 ZIP 隨附的歷史結果，並非本次上傳後重新執行的結果。原始 Windows 虛擬環境與 Python 快取未加入儲存庫；請在自己的作業系統安裝依賴。
