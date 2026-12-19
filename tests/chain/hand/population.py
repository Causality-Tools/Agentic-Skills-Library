"""spatial-summary needs one population row per area: sums the sites' headcount by region. Run from the project folder.

  python population.py <sites.csv> <region column> <headcount column> <out.csv>      writes columns region, headcount
"""
import pathlib, sys
import pandas as pd

src, key, col, out = sys.argv[1:5]
t = pd.read_csv(src)[[key, col]].rename(columns={key: "region", col: "headcount"})
pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
t.groupby("region", as_index=False)["headcount"].sum().to_csv(out, index=False)
print(f"areas {t['region'].nunique()}, sites {len(t)}")
