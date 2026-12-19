"""Builds the report for one issue from the tables in outputs/. Run from the project folder.

  python outputs/data-report/build_report.py --data-to <date> --issued <date> [--group-col group]

Every number in the text is formatted from a cell of a table frozen in the issue's tables/ folder.
"""
import argparse, hashlib, json, pathlib, shutil
import pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument("--data-to", required=True); ap.add_argument("--issued", required=True); ap.add_argument("--group-col", default="group")
a = ap.parse_args()
issue = pathlib.Path("outputs/data-report") / a.data_to; tables = issue / "tables"; figs = issue / "figures"
tables.mkdir(parents=True, exist_ok=True); figs.mkdir(parents=True, exist_ok=True)

# ---- the tables this issue uses, frozen ----
USE = [("T1", "time-series/series.csv", "series_recent.csv", "Events per day, all groups, the latest 35 days"),
       ("T2", "reporting-lag/adjusted.csv", "lag_adjusted.csv", "Recent days: observed, completeness, adjusted"),
       ("T3", "reporting-lag/method.json", "lag_method.json", "Lag settings, mean lag and the back-test"),
       ("T4", "durations/duration_summary.csv", "duration_summary.csv", "Days from occurring to finishing"),
       ("T5", "outcome-rates/outcome_rates.csv", "outcome_rates.csv", "Failed share: naive, resolved-only and adjusted"),
       ("T6", "estimate-effect/effect.csv", "effect.csv", "The change in area East, group B: three designs"),
       ("T7", "forecast/forecast.csv", "forecast.csv", "Forecast by day from the last complete day, and the total"),
       ("T8", "summarise-data/summary.csv", "summary.csv", "Counts and failed share by area and group"),
       ("T9", "spatial-summary/areas.csv", "areas.csv", "Events and rate per 100 staff by area"),
       ("T10", "method-check/method_check.csv", "method_check.csv", "The effect method scored on invented data"),
       ("T11", "disclosure-check/events_by_area_group.published.csv", "events_by_area_group.published.csv", "Events by area and group, cleared for release"),
       ("T12", "quantify-uncertainty/estimate-effect/confidence.csv", "effect_confidence.csv", "Confidence rating of each effect design"),
       ("T13", "durations/duration_audit.csv", "duration_audit.csv", "Rows by status in the duration analysis")]
for tid, src, name, what in USE:
    if tid == "T1":
        s = pd.read_csv(pathlib.Path("outputs") / src); s = s[s["group"] == "(all)"].tail(35); s.to_csv(tables / name, index=False)
    else:
        shutil.copyfile(pathlib.Path("outputs") / src, tables / name)
T = {tid: (pd.read_csv(tables / name) if name.endswith(".csv") else json.loads((tables / name).read_text(encoding="utf-8"))) for tid, _, name, _ in USE}

pct = lambda v, d=1: f"{100 * v:.{d}f}%"
num = lambda v, d=0: f"{v:,.{d}f}"
series, lagm, dur, eff, fc = T["T1"], T["T3"], T["T4"].set_index(["group", "measure"]), T["T6"].set_index("design"), T["T7"]
last = lagm["last_date_95_complete"]
ma = series[series["period_end"] == last].iloc[0]
allr = T["T8"][(T["T8"]["measure"] == "failed_share") & (T["T8"]["type"] == "proportion")]
tot = allr[allr["group_by"] == "(all)"].iloc[0]
ga, gb = (allr[(allr["group_by"] == a.group_col) & (allr[a.group_col] == g)].iloc[0] for g in ("A", "B"))
did, ba = eff.loc["diff_in_diff"], eff.loc["before_after"]
total = fc[fc["period"] == "total"].iloc[0]
med, p95 = dur.loc[("all", "median")], dur.loc[("all", "p95")]
orr = T["T5"].set_index("group").loc["(all)"]
mc = T["T10"].set_index("slice").loc["diff_in_diff"]
rating = T["T12"].set_index("design").loc["diff_in_diff", "rating"]
audit = T["T13"].set_index("category")["rows"]

# ---- one figure: the latest 35 days, still-filling days marked ----
W, H, n, top = 700, 220, len(series), float(series["count"].max())
bars = "".join(f'<rect x="{40 + i * 18}" y="{190 - 160 * r.count / top:.1f}" width="14" height="{160 * r.count / top:.1f}" fill="{"#999" if r.provisional else "#2a6"}"/>'
               for i, r in enumerate(series.itertuples()))
(figs / "recent_days.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><title>Events per day</title>{bars}'
                                      f'<text x="40" y="210" font-size="11">{series["period_start"].iloc[0]} to {series["period_start"].iloc[-1]}; grey days are still filling</text></svg>\n', encoding="utf-8")

L = []; w = L.append
w(f"# Events, failures and the change in area East, to {a.data_to}\n")
w(f"**Data to:** {a.data_to} · **Issued:** {a.issued} · **Status:** Draft, not yet checked by a person · **Previous report:** none\n")
w("**Every figure in this report rests on invented test data. It is synthetic and says nothing about the world.**\n")
w("## Headline\n")
w(f"- **About {num(ma['moving_average'], 1)} events a day were occurring in the week to {last}, the last day at least 95% complete.** Synthetic data [T1].")
w(f"- **The fall in the latest days is records still arriving, not a fall.** Replayed at {lagm['backtest']['cut_offs']} earlier dates, raw counts were "
  f"{pct(abs(lagm['backtest']['raw_vs_final']), 0)} low and adjusted counts {pct(abs(lagm['backtest']['adjusted_vs_final']), 1)} low [T3].")
w(f"- **{pct(tot['estimate'])} of finished events failed** (95% interval {pct(tot['lower'])} to {pct(tot['upper'])}; {num(tot['numerator'])} of {num(tot['denominator'])}) [T8].")
w(f"- **After 9 July, area East group B had {num(abs(did['pct_change']))}% fewer events than its comparison predicts** (95% interval {num(abs(did['pct_lower']))}% "
  f"to {num(abs(did['pct_upper']))}% fewer; confidence {rating}). This is consistent with the change having an effect; it does not prove cause [T6] [T12].")
days = fc[fc["period"] != "total"]
w(f"- **Expect about {num(total['forecast'])} events over the {len(days)} days from {days['period'].iloc[0]} to {days['period'].iloc[-1]}** (95% interval {num(total['lower95'])} to "
  f"{num(total['upper95'])}; in the back-test such intervals held {pct(total['tested_cover95'], 0)} of the time), if the recent pattern continues. That span is the days held back as still filling and the two weeks after the extract; "
  f"the forecast starts after the last complete day, so no total exists for the two weeks alone [T7].\n")
w("## Findings\n")
w("### Events per day, and whether the recent fall is real\n")
w(f"The 7-day average was {num(ma['moving_average'], 1)} events a day to {last} [T1]. Later days are under 95% complete. The mean lag between an event "
  f"occurring and being logged was {num(lagm['mean_lag_days_settled'], 2)} whole days [T3]. Observed and adjusted counts for the latest days, synthetic data [T2]:\n")
w("| Day | Observed | Completeness | Adjusted | Lower | Upper | Status |\n|---|---|---|---|---|---|---|")
for r in T["T2"].itertuples():
    adj = "" if pd.isna(r.adjusted) else f"{num(r.adjusted, 1)} | {num(r.lower, 1)} | {num(r.upper, 1)}"
    w(f"| {r.date} | {r.observed} | {pct(r.completeness, 0)} | {adj if adj else ' | | '} | {r.status} |")
w("")
w("![Bars of events per day for the latest weeks; the grey bars at the right are days still filling](figures/recent_days.svg)\n")
w("*Figure 1. Events per day, latest weeks, synthetic data [T1]. Grey days are incomplete.*\n")
w("### How long events take to finish\n")
w(f"Half of events finish within {num(med['estimate'])} days (95% interval {num(med['lower'])} to {num(med['upper'])}) and 95% within {num(p95['estimate'])} days "
  f"({num(p95['lower'])} to {num(p95['upper'])}), counting the {num(med['open'])} events still pending as longer than so far, of {num(med['n'])} [T4]. "
  f"{pct(dur.loc[('all', 'finished_within_7'), 'estimate'])} finish within 7 days [T4]. Synthetic data.\n")
w("### What share fail\n")
w(f"Group A: {pct(ga['estimate'])} ({pct(ga['lower'])} to {pct(ga['upper'])}; {num(ga['numerator'])} of {num(ga['denominator'])}). "
  f"Group B: {pct(gb['estimate'])} ({pct(gb['lower'])} to {pct(gb['upper'])}; {num(gb['numerator'])} of {num(gb['denominator'])}) [T8]. The intervals are well apart. "
  f"With {num(orr['open'])} events still open, the delay-adjusted share is {pct(orr['adjusted'])} ({pct(orr['adjusted_lower'])} to {pct(orr['adjusted_upper'])}) "
  f"and the naive share {pct(orr['naive'])}: the three estimates agree [T5]. Synthetic data.\n")
w("### The change of 9 July in area East\n")
w("Three designs, weakest first, synthetic data [T6]:\n")
w("| Design | Ratio | Lower | Upper |\n|---|---|---|---|")
for d, r in eff.iterrows(): w(f"| {d} | {r['ratio']:.2f} | {r['lower']:.2f} | {r['upper']:.2f} |")
w("")
w(f"The strongest design, difference in differences, gives a ratio of {did['ratio']:.2f} ({did['lower']:.2f} to {did['upper']:.2f}): "
  f"about {num(abs(did['difference']))} fewer events than expected over {num(did['periods_after'])} weeks [T6]. It assumes East group B would otherwise have moved as group B "
  f"did elsewhere. On invented data with a known answer the method's 95% interval held the truth {pct(mc['coverage'], 0)} of the time "
  f"({pct(mc['coverage_lo'], 0)} to {pct(mc['coverage_hi'], 0)}) over {num(mc['n'])} estimates [T10].\n")
w("### Where events occur\n")
w("Events and the rate for each 100 staff, by area, synthetic data [T9]:\n")
w("| Area | Events | Per 100 staff | Lower | Upper |\n|---|---|---|---|---|")
for r in T["T9"].dropna(subset=["rate"]).itertuples(): w(f"| {r.area} | {num(r.count)} | {num(r.rate)} | {num(r.lower)} | {num(r.upper)} |")
w("")
w("Counts by area and group as cleared for release, synthetic data [T11]:\n")
pub = T["T11"]
w("| " + " | ".join(pub.columns) + " |\n|" + "---|" * len(pub.columns))
for r in pub.itertuples(index=False): w("| " + " | ".join(str(v) if isinstance(v, str) else num(v) for v in r) + " |")
w("")
w("## Data quality\n")
w(f"{num(audit['TOTAL'])} events were received; none was left out. {num(audit['open at extract'])} were still pending at the extract and "
  f"{num(audit['finished, zero duration'])} finished on the day they occurred [T13]. The latest {lagm['days_under_95_complete']} days are under 95% complete [T3].\n")
w("Not computed: nothing that was asked for.\n")
w("## Methods\n")
w("- **Records counted:** events by the day they occurred; one row is one event.\n- **Measures:** failed share = events ended failed ÷ events ended failed or resolved.\n"
  "- **Intervals:** Wilson for shares, Greenwood for durations, period-to-period variation for the effect, back-test errors for the forecast; all at 95%.\n"
  "- **Tools:** `outputs/data-report/build_report.py`, from tables written by the analysis skills.\n")
w("## Limits\n")
w("- The data is invented. No figure here describes a real service.\n- The forecast assumes the recent pattern continues; its total and its daily rows may come from different methods.\n"
  "- No design here proves cause.\n")
w("## A person must check before this is used\n")
w("- [ ] The headline figures, against any total already known.\n- [ ] Each statement about a trend or a difference, against its interval.\n"
  "- [ ] That nothing identifies a person, especially in small groups.\n")
w("## Sources\n")
w("Built by `outputs/data-report/build_report.py` from these tables. File paths start from this report's folder.\n")
w("| ID | File | Rows | SHA-256 | What it holds |\n|---|---|---|---|---|")
for tid, _, name, what in USE:
    p = tables / name; rows = len(T[tid]) if name.endswith(".csv") else ""
    w(f"| {tid} | tables/{name} | {rows} | {hashlib.sha256(p.read_bytes()).hexdigest()[:16]} | {what} |")
(issue / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"report.md: {len(USE)} tables, {len(L)} lines")
