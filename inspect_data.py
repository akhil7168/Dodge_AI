import pandas as pd
import json

excel_file = 'dataset.xlsx'
xl = pd.ExcelFile(excel_file, engine='openpyxl')
print(f"Sheets: {xl.sheet_names}")

summary = {}
for sheet in xl.sheet_names:
    df = xl.parse(sheet)
    summary[sheet] = {
        "columns": list(df.columns),
        "shape": df.shape,
        "sample": df.head(2).to_dict(orient="records")
    }

with open("dataset_summary.json", "w") as f:
    json.dump(summary, f, indent=2, default=str)
print("Summary written to dataset_summary.json")
