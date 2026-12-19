"""quantify-uncertainty step 5, written for this project: the headline recomputed at each end of an assumption's range."""
import pathlib
import pandas as pd

out = pathlib.Path("outputs/quantify-uncertainty"); out.mkdir(parents=True, exist_ok=True)
s = pd.read_csv("outputs/summarise-data/summary.csv")
r = s[(s["measure"] == "failed_share") & (s["group_by"] == "(all)") & (s["type"] == "proportion")].iloc[0]
o = pd.read_csv("outputs/outcome-rates/outcome_rates.csv").set_index("group").loc["(all)"]
k, n, pending = int(r["numerator"]), int(r["denominator"]), int(o["open"])
low, high = k / (n + pending), (k + pending) / (n + pending)          # no pending event fails; every pending event fails
half = (r["upper"] - r["lower"]) / 2
rows = [dict(id="A1", assumption="pending events will end the way finished ones did", value="same share", low="none fail", high="all fail",
             headline=round(r["estimate"], 6), headline_low=round(low, 6), headline_high=round(high, 6), swing=round(high - low, 6),
             changes_conclusion="no" if high - low <= 2 * half else "yes: wider than the interval")]
pd.DataFrame(rows).to_csv(out / "sensitivity.csv", index=False)
print(f"sensitivity rows {len(rows)}")
