"""Export chart-ready JSON for the summary page from Data/Microplastic_Data_GoM.csv.

Run from the repository root:  python summary/export_results.py

The CSV is loaded exactly as 0_Analyze_Data.py and 1_Backward_Model.py load it
(names=..., header=1), and the selections are the ones those scripts apply. The
reference for every count is the raw file read with its own header row. No
trajectory output is read: current_op_run.nc is not on this machine.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
CSV = REPO / "Data" / "Microplastic_Data_GoM.csv"
OUT = Path(__file__).resolve().parent / "data"
NAMES = ['date', 'lat', 'lon', 'loc_oc', 'loc_reg', 'density', 'unit', 'method']


def r(x, n=4):
    return [None if pd.isna(v) else round(float(v), n) for v in x]


raw = pd.read_csv(CSV)                                        # reference: file header honoured
df = pd.read_csv(CSV, names=NAMES, parse_dates=[0], header=1)  # as in both scripts
start = pd.Timestamp("1993-01-01")
rel = df[df.date > start]                                      # 1_Backward_Model.py
pos = df[df.density > 0]
pos30 = df[(df.density > 0) & (df.density < 30)]               # 0_Analyze_Data.py, plot 2
atl = df[(df.density > 0) & (df.loc_oc == 'Atlantic Ocean')]   # 0_Analyze_Data.py, plot 3
per_date = df.groupby('date').size()
df['counts'] = df.groupby('date')['lat'].transform('count')

res = {}
res["input_stats"] = {"items": [
    {"label": "Rows in the CSV", "value": int(len(raw)), "note": "one net sample per row"},
    {"label": "Rows the scripts load", "value": int(len(df)), "note": "header=1 drops the first sample"},
    {"label": "Sampling period", "value": f"{df.date.min():%Y-%m-%d} to {df.date.max():%Y-%m-%d}",
     "note": f"{df.date.nunique()} distinct dates"},
    {"label": "Latitude range", "value": f"{df.lat.min():.2f} to {df.lat.max():.2f}", "note": "degrees north"},
    {"label": "Longitude range", "value": f"{df.lon.min():.2f} to {df.lon.max():.2f}", "note": "degrees east"},
    {"label": "Rows labelled Gulf of Mexico", "value": int((df.loc_reg == 'Gulf of Mexico').sum()),
     "note": "Location-Regions column"},
]}

res["accounting"] = {"columns": ["Selection", "Where it is applied", "Rows", "Share of file (%)"], "rows": [
    [name, where, int(n), round(100 * n / len(raw), 1)] for name, where, n in [
        ("All rows, header row honoured (reference)", "pandas default", len(raw)),
        ("Loaded with names=..., header=1", "both scripts, both notebooks", len(df)),
        ("density > 0", "intermediate", len(pos)),
        ("0 < density < 30", "0_Analyze_Data.py, second map", len(pos30)),
        ("density > 0 and Location-Oceans = Atlantic Ocean", "0_Analyze_Data.py, third map", len(atl)),
        ("date > 1993-01-01 (particles released)", "1_Backward_Model.py", len(rel)),
    ]]}

reg = df.loc_reg.fillna("(blank)").value_counts()
oc = df.loc_oc.value_counts()
res["regions"] = {"columns": ["Column", "Value", "Rows", "Released after 1993-01-01"], "rows":
    [["Location-Oceans", k, int(v), int((rel.loc_oc == k).sum())] for k, v in oc.items()] +
    [["Location-Regions", k, int(v), int((rel.loc_reg.fillna("(blank)") == k).sum())] for k, v in reg.items()]}

years = list(range(int(df.date.dt.year.min()), int(df.date.dt.year.max()) + 1))
ya = df.date.dt.year.value_counts().reindex(years, fill_value=0)
yr = rel.date.dt.year.value_counts().reindex(years, fill_value=0)
res["per_year"] = {"x": years, "xlabel": "Year", "ylabel": "Samples",
                   "series": [{"name": "All loaded rows", "y": [int(v) for v in ya], "mode": "lines+markers"},
                              {"name": "Released as particles (date > 1993-01-01)", "y": [int(v) for v in yr],
                               "mode": "lines+markers", "dash": "dot"}]}

res["per_date"] = {"columns": ["Quantity", "Value"], "rows": [
    ["Distinct sampling dates, all rows", int(per_date.size)],
    ["Distinct release dates after 1993-01-01", int(rel.date.nunique())],
    ["Mean samples per date", round(float(per_date.mean()), 3)],
    ["Largest number of samples on one date", int(per_date.max())],
    ["Value printed by 0_Analyze_Data.py as 'Max number of points per day' (row-weighted mean)",
     round(float(df.counts.mean()), 3)],
]}

res["density_stats"] = {"columns": ["Quantity", "Value (pieces/m3)"], "rows": [
    ["Rows with density = 0", int((df.density == 0).sum())],
    ["Median, all rows", round(float(df.density.median()), 5)],
    ["Median, density > 0", round(float(pos.density.median()), 5)],
    ["95th percentile, density > 0", round(float(pos.density.quantile(0.95)), 4)],
    ["Maximum", round(float(df.density.max()), 3)],
]}
res["density_hist"] = {"series": [
    {"name": "All positive densities", "values": r(np.log10(pos.density), 3)},
    {"name": "Atlantic Ocean, positive", "values": r(np.log10(atl.density), 3)}],
    "xlabel": "log10 density (pieces/m3)", "nbins": 50}

res["map_counts"] = {"title": "Samples sharing the same date", "lon": r(df.lon, 2), "lat": r(df.lat, 2),
                     "value": [int(v) for v in df.counts], "label": "samples on that date", "units": "count",
                     "scale": "sequential"}
res["map_density"] = {"title": "Atlantic Ocean rows with density > 0", "lon": r(atl.lon, 2), "lat": r(atl.lat, 2),
                      "value": r(np.log(atl.density), 3), "label": "ln density", "units": "ln(pieces/m3)",
                      "scale": "sequential"}

res["test_stats"] = {"items": [
    {"label": "Test files", "value": 0, "note": "no tests/ folder, no test_*.py"},
    {"label": "Tests run", "value": 0, "note": "nothing to run"},
    {"label": "Coverage", "value": "not measured", "note": "no suite"},
    {"label": "Trajectory output checked", "value": "no", "note": "current_op_run.nc not on this machine"},
]}

OUT.mkdir(exist_ok=True)
txt = json.dumps(res, separators=(",", ":"))
(OUT / "results.json").write_text(txt)
print(f"wrote {OUT/'results.json'} ({len(txt)/1e6:.2f} MB)")
for k in ("accounting", "regions", "per_date", "density_stats"):
    print(k); [print("  ", row) for row in res[k]["rows"]]
print(res["input_stats"])
