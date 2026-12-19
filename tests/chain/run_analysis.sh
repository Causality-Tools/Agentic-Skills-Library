#!/bin/bash
# The analysis and reporting chain, end to end, each skill by its documented command, into a fresh project.
#
#   bash tests/chain/run_analysis.sh <work folder> --from <prep project>     on the preparation chain's output: the real path
#   bash tests/chain/run_analysis.sh <work folder>                           on plain intake output
#   ... [--runs 100]                                                         invented datasets for method-check
#
# <prep project> is the project/ folder that run_prep.sh left. It is copied, never changed: the analysis carries on in
# the copy, on data/ready/ with the renamed columns and their __clean twins, and the logs carry on from the
# preparation's lines. Without --from the fixture goes through data-intake only and its tables stand in for ready data.
# Ends with a verdict: exit 0 only if every exit code was the one wanted, the log contract held after every stage, and
# the figures agree with what tests/fixtures/truth.json says was planted. Where a config needs "confirmed": true,
# THE TEST PLAYS THE PERSON (hand/person.py). That is right for a test on invented data and nowhere else.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
WORK="$1"; shift; FROM=""; RUNS=100
while [ $# -gt 0 ]; do case "$1" in
  --from) FROM="$2"; shift 2;; --runs) RUNS="$2"; shift 2;; *) echo "unknown option $1"; exit 2;; esac; done
command -v node > /dev/null || { echo "node is needed: the dashboard page is tested under it"; exit 2; }
if [ -n "$FROM" ]; then
  [ -f "$FROM/data/ready/events.csv" ] || { echo "$FROM holds no data/ready/events.csv: give the project folder run_prep.sh left"; exit 2; }
  FROM="$(cd "$FROM" && pwd)"
fi
begin "$WORK"; WIKI="$W/wiki"; EV=data/ready/events.csv

if [ -n "$FROM" ]; then        # the columns as the preparation chain leaves them
  OCC=occurred_on__clean; LOGGED=logged_on__clean; FIN=finished_on__clean; GRP=team; REGION=region__clean; HEADCOUNT=headcount__clean
  rmdir "$P" && cp -R "$FROM" "$P" && cd "$P" || exit 2
  STAGE=preparation; end_stage                                  # the log lines the analysis must leave alone
else                           # the columns as the fixture has them
  OCC=occurred; LOGGED=logged; FIN=finished; GRP=group; REGION=region; HEADCOUNT=headcount
  receive; cd "$P" || exit 2
  stage data-intake
  IT="$SK/data-intake/scripts/intake.py"
  run 0 "intake check" py "$IT" --in "$W/received" --out . --check
  run 2 "intake drafts its plan and stops" py "$IT" --in "$W/received" --out .
  person config/data-intake.json confirmed=true params.as_of="\"$ASOF\"" params.purpose='"chain test"' params.source='"invented fixture"' \
    confirmed_by="\"$WHO\"" confirmed_on="\"$TODAY\""
  run 0 "intake" py "$IT" --in "$W/received" --out .
  mkdir -p data/ready && cp data/work/data-intake/events.csv data/work/data-intake/requests.csv data/work/data-intake/sites.csv data/ready/
  decide "as-of $ASOF; events, requests and sites copied to data/ready as the ready data for this test"
  end_stage
fi
config() { py "$H/columns.py" "$C/$1" "config/$1" occurred=$OCC logged=$LOGGED finished=$FIN group=$GRP; }   # what Claude drafts, in this data's column names
confirm() { person "config/$1" confirmed=true confirmed_by="\"$WHO\"" confirmed_on="\"$TODAY\""; }
# accept <config> <rule> <why>: a stop rule fired by design on this fixture. The test, playing the person, reads the
# STOP line and adds the rule to "accept" in that skill's config. Claude never does this.
accept() { [ -f "config/$1" ] || echo '{}' > "config/$1"; py "$H/person_adds.py" "config/$1" accept "$2"; decide "stop rule $2 accepted in config/$1: $3"; }

stage summarise-data
config measures.json
SU="$SK/summarise-data/scripts/summarise.py"
run 0 "summarise check" py "$SU" --in $EV --out outputs/summarise-data --config config/measures.json --check
run 2 "summarise refused unconfirmed" py "$SU" --in $EV --out outputs/summarise-data --config config/measures.json
person config/measures.json confirmed=true confirmed_by="\"$WHO\""
run 0 "summarise" py "$SU" --in $EV --out outputs/summarise-data --config config/measures.json
decide "failed share = failed over failed or resolved; pending in neither count"
end_stage

stage time-series
TS="$SK/time-series/scripts/build_series.py"
TSD="--in $EV --date-col $OCC --end $ASOF --out outputs/time-series --period D --ma 7 --ma-kind trailing"
run 1 "series check stopped: the trend bends in the growth window" py "$H/stopped_by.py" trend-bends "$TS" $TSD --check
accept time-series.json trend-bends "8 days hold a weekly rhythm, not a bend; no growth rate will be quoted from this window"
run 0 "series check" py "$TS" $TSD --config config/time-series.json --check
decide "series by the day the event occurred, daily, to be rerun once the last complete day is known"
end_stage

stage reporting-lag
RL="$SK/reporting-lag/scripts/lag_adjust.py"
run 0 "lag check" py "$RL" --in $EV --out outputs/reporting-lag --event-col $OCC --record-col $LOGGED --as-of $ASOF --check
run 0 "lag adjust" py "$RL" --in $EV --out outputs/reporting-lag --event-col $OCC --record-col $LOGGED --as-of $ASOF --period W
LAST=$(py -c 'import json; print(json.load(open("outputs/reporting-lag/method.json", encoding="utf-8"))["last_date_95_complete"])')
echo "handed on: last complete day $LAST"
decide "floor 0.5, default longest lag, no window; last day at least 95% complete $LAST"
end_stage

stage time-series
run 0 "daily series" py "$TS" $TSD --last-complete "$LAST" --group $GRP --config config/time-series.json
run 0 "weekly series" py "$TS" --in $EV --date-col $OCC --end $ASOF --out outputs/time-series/weekly --period W --last-complete "$LAST"
decide "days after $LAST marked provisional; weekly series beside the daily one for the trend"
end_stage

stage durations
DU="--in $EV --start $OCC --end $FIN --extract $ASOF --out outputs/durations"
run 0 "durations check" py "$SK/durations/scripts/duration_km.py" $DU --check
run 0 "durations" py "$SK/durations/scripts/duration_km.py" $DU --by $GRP --within 3,7,14
run 0 "durations fit" py "$SK/durations/scripts/duration_fit.py" $DU --mode censored --recorded floor
decide "occurred to finished; open and finished items; durations are completed whole days; a blank end means still pending"
end_stage

stage outcome-rates
OR="$SK/outcome-rates/scripts/outcome_rates.py"; ORA="--in $EV --start-col $OCC --end-col $FIN --outcome-col outcome --outcome failed --closed failed,resolved --group $GRP"
run 0 "outcome rates check" py "$OR" $ORA --out outputs/outcome-rates --as-of $ASOF --check
run 0 "outcome rates" py "$OR" $ORA --out outputs/outcome-rates --as-of $ASOF
run 0 "outcome rates as of an earlier day" py "$OR" $ORA --out outputs/outcome-rates/as-of-2026-09-01 --as-of 2026-09-01
decide "outcome of interest failed; finished means failed or resolved; naive quoted, all three shown"
end_stage

stage spatial-summary
SP="$SK/spatial-summary/scripts/spatial_summary.py"; SPA="--in $EV --areas data/raw/regions.geojson --area-key region --area-col area --out outputs/spatial-summary"
run 0 "spatial check" py "$SP" $SPA --check
run 2 "spatial refused: one population row per area is needed" py "$SP" $SPA --population data/ready/sites.csv --pop-key $REGION --pop-col $HEADCOUNT --per 100
run 0 "population by area" py "$H/population.py" data/ready/sites.csv $REGION $HEADCOUNT data/work/spatial-summary/population.csv
run 0 "spatial" py "$SP" $SPA --population data/work/spatial-summary/population.csv --pop-key region --pop-col headcount --per 100 --assigned data/work/spatial-summary/assigned.csv
decide "areas by name; rate per 100 staff, headcount summed over the sites of each area"
end_stage

stage estimate-effect
config estimate-effect.json
EF="$SK/estimate-effect/scripts/effect.py"
run 0 "effect check, before-period only" py "$EF" --in $EV --config config/estimate-effect.json --out outputs/estimate-effect --check
run 2 "effect refused unconfirmed" py "$EF" --in $EV --config config/estimate-effect.json --out outputs/estimate-effect
confirm estimate-effect.json
run 0 "effect" py "$EF" --in $EV --config config/estimate-effect.json --out outputs/estimate-effect
decide "plan confirmed before the after-period was read: East group B against group B elsewhere, weekly, 2026-01-01 to 2026-11-28"
end_stage

stage forecast
BT="$SK/forecast/scripts/backtest.py"; BTA="--in outputs/time-series/series.csv --date period_start --value count --where group=(all) --freq D --out outputs/forecast"
run 1 "forecast check without a last complete day (a stop rule)" py "$H/stopped_by.py" tail-looks-incomplete "$BT" $BTA --check
run 1 "forecast stopped: no method beats the baseline on the total" py "$H/stopped_by.py" no-method-beats-baseline "$BT" $BTA --last-complete "$LAST" --horizon 21
accept forecast.json no-method-beats-baseline "the total is quoted from the baseline, and the report says so"
run 0 "forecast" py "$BT" $BTA --last-complete "$LAST" --horizon 21 --config config/forecast.json
decide "21 days ahead from $LAST (7 held back as still filling, then the 14 asked for), daily, from the time-series table"
# The join with reporting-lag: its adjusted days extend the history, and the total covers only the 14 days asked for.
BTJ="--in outputs/time-series/series.csv --date period_start --value count --where group=(all) --freq D --out outputs/forecast/from-adjusted"
run 0 "forecast from the adjusted series, total over the 14 days asked for" py "$BT" $BTJ --last-complete "$LAST" --adjusted outputs/reporting-lag/adjusted.csv \
  --horizon 15 --total-from 2 --total-to 15 --config config/forecast.json
run 2 "forecast refused: a total beyond the horizon tested" py "$BT" $BTJ --last-complete "$LAST" --horizon 15 --total-to 16 --config config/forecast.json
decide "a second forecast from reporting-lag's adjusted days: 15 days ahead, total over days 2 to 15, the two weeks asked for"
end_stage

stage quantify-uncertainty
cp "$C/quantify-uncertainty.json" config/quantify-uncertainty.json
RC="$SK/quantify-uncertainty/scripts/rate_confidence.py"
run 0 "bootstrap" py "$SK/quantify-uncertainty/scripts/bootstrap.py" --in $EV --out outputs/quantify-uncertainty --stat share --value outcome --equals failed --cluster $OCC --by $GRP --compare A,B
run 0 "sensitivity" py "$H/sensitivity.py"
run 0 "rating check" py "$RC" --config config/quantify-uncertainty.json --in outputs/summarise-data/summary.csv --out outputs/quantify-uncertainty/summarise-data --check
run 2 "rating refused unconfirmed" py "$RC" --config config/quantify-uncertainty.json --in outputs/summarise-data/summary.csv --out outputs/quantify-uncertainty/summarise-data
person config/quantify-uncertainty.json confirmed=true confirmed_by='"TEST STAND-IN"' confirmed_on="\"$TODAY\""
run 2 "rating refused: confirmed by a stand-in" py "$RC" --config config/quantify-uncertainty.json --in outputs/summarise-data/summary.csv --out outputs/quantify-uncertainty/summarise-data
confirm quantify-uncertainty.json
run 1 "rating stopped: more than half the forecast's figures rate Low" py "$H/stopped_by.py" mostly-low "$RC" --config config/quantify-uncertainty.json --in outputs/forecast/forecast.csv --out outputs/quantify-uncertainty/forecast
accept quantify-uncertainty.json mostly-low "single days are too fine to rely on; the forecast is quoted as a total"
for t in summarise-data/summary durations/duration_summary outcome-rates/outcome_rates estimate-effect/effect forecast/forecast reporting-lag/adjusted spatial-summary/areas quantify-uncertainty/bootstrap; do
  run 0 "rating of $t" py "$RC" --config config/quantify-uncertainty.json --in outputs/$t.csv --out outputs/quantify-uncertainty/${t%%/*}; done
decide "rating rule confirmed before rating: relative width 20% and 40%, 30 and 10 units; intervals cover sampling only"
end_stage

stage method-check
mkdir -p scripts; cp "$C/method-check.json" "$C/method-check.plan.json" config/; cp "$H/run_trials.py" scripts/
sed 's/mess=dict(duplicates=8, impossible_dates=6, placeholders=10)/mess=dict(duplicates=0, impossible_dates=0, placeholders=0)/' "$SK/synthetic-data/assets/make_synthetic.py" > scripts/make_synthetic.py
run 0 "the generator's planted faults were set to 0" grep -q 'mess=dict(duplicates=0, impossible_dates=0, placeholders=0)' scripts/make_synthetic.py
confirm method-check.plan.json
# A stopped run of the method is a run without an answer. So that no invented dataset is dropped, the person accepts
# every stop rule of the method in the trial plan; the checks' failures stay in each run's own output.
for r in too-few-periods under-5-a-period before-check-failed serial-correlation designs-disagree; do py "$H/person_adds.py" config/method-check.plan.json accept $r; done
decide "trial plan accepts the method's five stop rules, so that every invented dataset gives an answer"
[ "$RUNS" -ge 50 ] || accept method-check.json too-few-trials "a short test run of $RUNS datasets: coverage is shown, not judged"
run 0 "invented data" py scripts/make_synthetic.py --out data/work/synthetic-data
run 0 "trials" py scripts/run_trials.py --out outputs/method-check --method "$SK/estimate-effect/scripts/effect.py" --runs "$RUNS"
CC="$SK/method-check/scripts/coverage_check.py"; CCA="--in outputs/method-check/trials.csv --cluster run --config config/method-check.json"
run 0 "coverage check" py "$CC" $CCA --out outputs/method-check --where "condition=as designed" --by slice --check
run 0 "coverage, as designed" py "$CC" $CCA --out outputs/method-check --where "condition=as designed" --by slice
run 0 "coverage, inputs made worse" py "$CC" $CCA --out outputs/method-check/degraded --by condition,slice
run 0 "method verdict" py "$H/method_verdict.py"
decide "effect design tested on $RUNS invented datasets from the synthetic-data template; verdict in outputs/method-check/verdict.md"
end_stage

stage result-review
cp "$H/review.py" scripts/
run 0 "review" py scripts/review.py --template "$SK/result-review/assets/review-report.md" --date $TODAY
decide "draft review; no brief and no signer, so it went on and logged both as major findings, as it did that the reviewer produced the result; each table traced to its recorded command and one run again"
end_stage

stage disclosure-check
cp "$SK/disclosure-check/assets/disclosure-check.json" config/disclosure-check.json
run 0 "count table" py "$SK/disclosure-check/scripts/count_table.py" --in outputs/summarise-data/summary.csv --rows area --cols $GRP --value numerator \
  --where measure=events --where group_by=area+$GRP --out data/work/disclosure-check/events_by_area_group.csv
DC="$SK/disclosure-check/scripts/disclosure_check.py"; DCA="--in data/work/disclosure-check/events_by_area_group.csv --out outputs/disclosure-check --config config/disclosure-check.json"
run 0 "disclosure check" py "$DC" $DCA --check
run 2 "disclosure refused unconfirmed" py "$DC" $DCA
person config/disclosure-check.json confirmed=true confirmed_by='"Test stand-in"' confirmed_on="\"$TODAY\""
run 2 "disclosure refused: confirmed by a stand-in" py "$DC" $DCA
person config/disclosure-check.json confirmed_by="\"$WHO\""
run 0 "disclosure" py "$DC" $DCA
decide "minimum count 5, no rounding, zeros shown; nothing withheld"
end_stage

stage data-report
mkdir -p outputs/data-report; cp "$H/build_report.py" outputs/data-report/; cp "$C/data-report.json" config/data-report.json
run 0 "build the report" py outputs/data-report/build_report.py --data-to $ASOF --issued $TODAY --group-col $GRP
run 0 "check the report" py "$SK/data-report/scripts/check_report.py" --in outputs/data-report/$ASOF/report.md --config config/data-report.json --out outputs/data-report/$ASOF
decide "issue $ASOF, a draft, from 13 frozen tables"
end_stage

stage build-dashboard
BD="$SK/build-dashboard"; BDA="--in outputs/build-dashboard/src --out outputs/build-dashboard --config config/build-dashboard.json"
mkdir -p outputs/build-dashboard/src; cp "$BD/assets/template.html" "$BD/assets/style.css" "$BD/assets/app.js" "$H/generate.py" outputs/build-dashboard/src/
cp "$C/build-dashboard.json" config/build-dashboard.json
run 0 "dashboard data" py outputs/build-dashboard/src/generate.py --date-col $OCC --group-col $GRP
run 0 "dashboard check" py "$BD/scripts/build.py" $BDA --check
run 0 "dashboard" py "$BD/scripts/build.py" $BDA
run 0 "dashboard, public view" py "$BD/scripts/build.py" $BDA --public
run 0 "page test" node "$H/page_test.js" outputs/build-dashboard/dashboard.html
run 0 "page test, public view" node "$H/page_test.js" outputs/build-dashboard/dashboard-public.html
decide "analyst and public files built from month, area and group cells; test figures taken from summarise-data"
end_stage

stage publish-to-wiki
sh "$H/make_wiki.sh" "$WIKI"; cp "$H/publish.py" scripts/; cp "$C/publish-to-wiki.json" config/publish-to-wiki.json
run 0 "word list of personal values, kept in private/" py "$H/wordlist.py"
run 0 "publish" py scripts/publish.py --wiki "$WIKI" --report outputs/data-report/$ASOF/report.md --page Events-Report-$ASOF --published $TODAY
run 0 "check the wiki page" py "$SK/publish-to-wiki/scripts/check_wiki.py" --in "$WIKI" --pages Events-Report-$ASOF.md --config config/publish-to-wiki.json --out logs
decide "page Events-Report-$ASOF written to the stand-in wiki folder; nothing staged or committed"
end_stage

stage data-project-layout
run 0 "layout check: inputs unchanged" py "$SK/data-project-layout/scripts/project_layout.py" --out . --check
if [ -n "$FROM" ]; then        # the preparation's privacy plan, held to everything the analysis wrote.
  run 0 "leak scan of the analysis outputs and the wiki page" py "$SK/protect-personal-data/scripts/leak_scan.py" --in data/ready outputs logs "$WIKI" \
    --source data/work/find-duplicates --config config/protect-personal-data.json --out logs
fi
end_stage

finish analysis --group $GRP ${FROM:+--joined}
