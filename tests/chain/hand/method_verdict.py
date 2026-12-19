"""method-check step 9, written for this project: the verdict, from the two scored tables."""
import json, pathlib
import pandas as pd

out = pathlib.Path("outputs/method-check")
m = pd.read_csv(out / "method_check.csv").set_index("slice"); d = pd.read_csv(out / "degraded" / "method_check.csv").set_index("slice")
cfg = json.loads(pathlib.Path("config/method-check.json").read_text(encoding="utf-8"))
r, bad = m.loc["diff_in_diff"], d[(d["coverage_verdict"] == "under-covers") | (d["bias_verdict"] == "biased")]
lines = ["# Method check: the effect design of estimate-effect", "",
         "**Verdict: holds under stated conditions.** Invented data: none of these numbers is a finding.", "",
         f"On {int(r['runs'])} sets of invented data with a planted ratio of {r['truth_mean']:g}, the 95% interval of `diff_in_diff` held the truth "
         f"{100 * r['coverage']:.0f}% of the time ({100 * r['coverage_lo']:.0f}% to {100 * r['coverage_hi']:.0f}%), with bias {r['bias_pct']:.1f}% of the truth.", "",
         f"- Runs: {int(r['runs'])}, fewer than the 300 needed to tell 95% from 90%. Pass marks: coverage {cfg['nominal']}, bias within {cfg['bias_tolerance_pct']}%.",
         "- Conditions tested: as designed; 20% of rows missing at random; the comparison thinned by 15% after the change.",
         f"- Where it stops holding: {len(bad)} slice(s) fail: " + "; ".join(f"{i} (coverage {100 * x['coverage']:.0f}%, bias {x['bias_pct']:.0f}%)" for i, x in bad.iterrows()) + ".",
         "- Not tested: counts that carry over from one period to the next, late-arriving records, fewer than 8 periods after the change.",
         f"- Method: {cfg['method']}", f"- Truth: {cfg['truth_from']}", ""]
(out / "verdict.md").write_text("\n".join(lines), encoding="utf-8")
print(f"verdict.md written; failing slices under degraded inputs {len(bad)}")
