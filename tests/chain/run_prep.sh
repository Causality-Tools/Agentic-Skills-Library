#!/bin/bash
# The preparation chain, end to end, as a first-time user would run it: tests/fixtures/ arrives as the received files,
# and each skill's documented command runs in the pipeline's order, into a fresh project.
#
#   bash tests/chain/run_prep.sh <work folder>          the folder must be new or empty, and outside the library
#
# Leaves <work folder>/project (the prepared project, data/ready/ filled) and ends with a verdict: exit 0 only if every
# exit code was the one wanted, the log contract held after every stage, and what the skills found is what
# tests/fixtures/truth.json says was planted. Where a config needs "confirmed": true, THE TEST PLAYS THE PERSON: it
# copies the confirmed config from tests/chain/configs/. That is right for a test on invented data and nowhere else.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
begin "$1"; receive; cd "$P" || exit 2
IN="$W/received"

draft() { py -c 'import json,sys; c=json.load(open(sys.argv[1], encoding="utf-8")); c["confirmed"]=False
json.dump(c, open(sys.argv[2], "w", encoding="utf-8"), indent=1, ensure_ascii=False)' "$C/$1" "config/$1"; }   # what Claude drafts
confirm() { cp "$C/$1" "config/$1"; person "config/$1" confirmed_by="\"$WHO\"" confirmed_on="\"$TODAY\""; }   # the test plays the person: the flag and their name, in the file
RC="$SK/data-project-layout/scripts/record_confirmation.py"
said_yes() {                                                    # the test plays the person, saying yes in words to the draft
  run 0 "config $1 confirmed, the person's words recorded" py "$RC" --config "config/$1" --by "$WHO" --words "$2" --on "$TODAY"; }
state() { py "$SK/data-pipeline/scripts/run_state.py" --out . "$@"; }
approve() {                                                     # the test plays the person: asked, they said yes in these words
  run 0 "gate $1 approved, the person's words recorded" state --approve "$1" --by "$WHO" --words "$2" --on "$TODAY"; }

stage data-project-layout
run 0 "pipeline: earlier run?" state --check
run 0 "layout check" py "$SK/data-project-layout/scripts/project_layout.py" --out . --check
run 0 "layout" py "$SK/data-project-layout/scripts/project_layout.py" --out .
cp "$C/data-pipeline.json" config/data-pipeline.json
run 0 "record layout" state --stage data-project-layout --status done
end_stage

stage data-intake
run 0 "intake check" py "$SK/data-intake/scripts/intake.py" --in "$IN" --out . --check
run 2 "intake drafts its plan and stops" py "$SK/data-intake/scripts/intake.py" --in "$IN" --out .
person config/data-intake.json confirmed=true params.purpose='"prepare service desk tables for analysis"' params.source='"service desk export, made up"' \
  params.as_of="\"$ASOF\"" params.period_start='"2025-11-01"' params.period_end="\"$ASOF\"" params.day_first=true
run 2 "intake refused: the flag set by hand with no name" py "$SK/data-intake/scripts/intake.py" --in "$IN" --out .
person config/data-intake.json confirmed_by="\"$WHO\"" confirmed_on="\"$TODAY\""
run 0 "intake" py "$SK/data-intake/scripts/intake.py" --in "$IN" --out .
run 0 "record intake" state --stage data-intake --status done --in data/work/data-intake
end_stage

stage data-profile
PR="$SK/data-profile/scripts/profile_tables.py"
run 0 "profile check" py "$PR" --in data/work/data-intake --out outputs/data-profile --check
run 0 "profile, shapes only" py "$PR" --in data/work/data-intake --out outputs/data-profile
confirm data-profile.json
run 0 "profile, personal list confirmed" py "$PR" --in data/work/data-intake --out outputs/data-profile --config config/data-profile.json
printf '# Profile summary\n\nFive tables; counts only. The ranked findings are in findings.csv.\n' > outputs/data-profile/summary.md
run 0 "record profile (a gate)" state --stage data-profile --status done --in outputs/data-profile
run 2 "next stage blocked by the gate" state --stage schema-map --status done
run 2 "approval with no words and no terminal is refused" state --approve data-profile --by "$WHO"
run 2 "approval with empty words is refused" state --approve data-profile --by "$WHO" --words "  "
run 2 "approval with no name is refused" state --approve data-profile --by "" --words "Yes, approved."
run 2 "approval from a test stand-in is refused" state --approve data-profile --by "Test stand-in" --words "Yes, approved."
run 2 "still blocked: nothing was approved" state --stage schema-map --status done
approve data-profile "Yes, I have read the findings and the personal columns. Approved, go on to the structure."
run 0 "recording the approved stage again changes nothing" state --stage data-profile --status done --in outputs/data-profile
end_stage

stage schema-map
SM="$SK/schema-map/scripts/apply_schema_map.py"
py -c 'import json,sys; d=json.load(open(sys.argv[1], encoding="utf-8"))
for c in d["tables"]["requests"]["columns"]: c["personal"] = c["personal"] and c["name"] not in ("opened_on", "closed_on")
json.dump(d, open("config/dictionary.json", "w", encoding="utf-8"), indent=1)' "$C/dictionary.json"   # a first draft that lost two personal marks in the rename
draft schema-map.json
run 1 "schema-map check: two columns confirmed personal at the profile are not personal in the dictionary (a blocker)" py "$SM" --in data/work/data-intake --out data/work/schema-map --check
cp "$C/dictionary.json" config/dictionary.json                  # the person decides: opened_on and closed_on are personal
run 0 "schema-map check" py "$SM" --in data/work/data-intake --out data/work/schema-map --check
said_yes schema-map.json "Yes, that mapping and dictionary are right. Apply it."
decide "the workbook's two sheets are an earlier partial copy and are left out; events.group becomes team"
run 0 "schema-map apply" py "$SM" --in data/work/data-intake --out data/work/schema-map
run 0 "record schema-map" state --stage schema-map --status done --in data/work/schema-map
end_stage

stage data-model
DM="$SK/data-model/scripts/check_model.py"
draft data-model.json
run 1 "model check (a repeated key is a blocker)" py "$DM" --in data/work/schema-map --out outputs/data-model --check
confirm data-model.json
run 1 "model test (a repeated key is a blocker)" py "$DM" --in data/work/schema-map --out outputs/data-model
run 0 "record data-model" state --stage data-model --status done --in outputs/data-model --note "key repeats: to find-duplicates"
approve data-model "Names, types and keys are right. The repeated key goes to find-duplicates. Approved."
end_stage

stage clean-dates
CD="$SK/clean-dates/scripts/clean_dates.py"
run 0 "dates audit, no config" py "$CD" --in data/work/schema-map --out data/work/clean-dates --check
draft clean-dates.json
run 0 "dates check with config" py "$CD" --in data/work/schema-map --out data/work/clean-dates --config config/clean-dates.json --check
run 2 "dates repair refused unconfirmed" py "$CD" --in data/work/schema-map --out data/work/clean-dates --config config/clean-dates.json
run 2 "a yes with empty words is refused" py "$RC" --config config/clean-dates.json --by "$WHO" --words "" --on "$TODAY"
run 2 "a yes from a test stand-in is refused" py "$RC" --config config/clean-dates.json --by "TEST STAND-IN" --words "Yes." --on "$TODAY"
run 2 "a yes with no name is refused" py "$RC" --config config/clean-dates.json --by " " --words "Yes." --on "$TODAY"
run 2 "dates repair still refused: nothing was confirmed" py "$CD" --in data/work/schema-map --out data/work/clean-dates --config config/clean-dates.json
said_yes clean-dates.json "Yes. The window, the pairs and the serials are right, go ahead with the repair."
run 0 "dates repair" py "$CD" --in data/work/schema-map --out data/work/clean-dates --config config/clean-dates.json
decide "request dates lie in 2026-01-01 to $ASOF; slashes are day first, dashes month first, as the columns prove; serials are dates"
run 0 "record clean-dates" state --stage clean-dates --status done --in data/work/clean-dates
end_stage

stage clean-values
CV="$SK/clean-values/scripts/clean_values.py"
py -c 'import json,sys; c=json.load(open(sys.argv[1], encoding="utf-8")); c["confirmed"]=False
for t in c["tables"].values():
    for s in t["columns"].values():
        for k in ("map", "units"):
            if k in s: s[k] = {}
json.dump(c, open("config/clean-values.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)' "$C/clean-values.json"   # the first draft: no mappings yet
run 1 "values first look (limits passed, as expected)" py "$CV" --in data/work/clean-dates --out data/work/clean-values --check
draft clean-values.json
run 0 "values check with mappings" py "$CV" --in data/work/clean-dates --out data/work/clean-values --check
said_yes clean-values.json "Agreed, those mappings and units are right. Apply them."
run 0 "values apply" py "$CV" --in data/work/clean-dates --out data/work/clean-values
run 0 "record clean-values" state --stage clean-values --status done --in data/work/clean-values
end_stage

stage clean-locations
MN="$SK/clean-locations/scripts/match_names.py"; CP="$SK/clean-locations/scripts/check_points.py"
py -c 'import json,sys; c=json.load(open(sys.argv[1], encoding="utf-8")); c["confirmed"]=False
c["tables"]["requests"]["names"][0]["mapping"]={}; c["tables"]["sites"]["points"]["repair_swapped"]=False
json.dump(c, open("config/clean-locations.json", "w", encoding="utf-8"), indent=1)' "$C/clean-locations.json"                  # the first draft: no mapping, no repair
run 0 "names check" py "$MN" --in data/work/clean-values --out data/work/clean-locations/names --config config/clean-locations.json --check
run 0 "points check" py "$CP" --in data/work/clean-values --out data/work/clean-locations --config config/clean-locations.json --check
draft clean-locations.json                                      # the person's answers written in: the mapping, and the swap may be repaired
said_yes clean-locations.json "Yes to the five spellings, and repair the swap that is proved."
run 0 "names apply" py "$MN" --in data/work/clean-values --out data/work/clean-locations/names --config config/clean-locations.json
run 0 "points apply" py "$CP" --in data/work/clean-locations/names --out data/work/clean-locations --config config/clean-locations.json
decide "sites.csv is the official list of site names; 5 spellings mapped; the proved swap of one site's coordinates is repaired"
run 0 "record clean-locations" state --stage clean-locations --status done --in data/work/clean-locations
end_stage

stage find-duplicates
FD="$SK/find-duplicates/scripts/find_duplicates.py"
draft find-duplicates.json
run 0 "duplicates look" py "$FD" --in data/work/clean-locations --out data/work/find-duplicates --check
said_yes find-duplicates.json "The key and the entity fields are right. Yes, remove the exact copies."
run 0 "duplicates apply" py "$FD" --in data/work/clean-locations --out data/work/find-duplicates
run 0 "record find-duplicates" state --stage find-duplicates --status done --in data/work/find-duplicates
approve find-duplicates "I have read the changes and the removed rows. Approved."
end_stage
STAGE=data-model
run 1 "model test again on the cleaned tables (6 keys still repeat)" py "$DM" --in data/work/find-duplicates --out outputs/data-model/after
end_stage

stage protect-personal-data
PS="$SK/protect-personal-data/scripts/pseudonymise.py"; LS="$SK/protect-personal-data/scripts/leak_scan.py"
draft protect-personal-data.json
run 0 "protect check" py "$PS" --in data/work/find-duplicates --out data/work/protect-personal-data --config config/protect-personal-data.json --check
said_yes protect-personal-data.json "Yes, that is how each column is to be treated."
run 0 "protect apply" py "$PS" --in data/work/find-duplicates --out data/work/protect-personal-data --config config/protect-personal-data.json
decide "names pseudonymised, contacts dropped, request dates to months, notes scanned; small groups accepted for use inside the team"
run 0 "leak scan after protection" py "$LS" --in data/work/protect-personal-data outputs logs --source data/work/find-duplicates --config config/protect-personal-data.json --out logs
mkdir -p "$W/nothing"                                           # an empty folder: a scan of nothing must not pass as clean
run 2 "leak scan of nothing is refused" py "$LS" --in "$W/nothing" --source data/work/find-duplicates --config config/protect-personal-data.json --out "$W/nothing-out"
cp "$W/last.out" "$W/leak-scan-of-nothing.out"
mkdir -p "$W/planted-leak"                                      # a real leak: a dropped column is back, with its values
py -c 'import csv, sys; rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
w = csv.writer(open(sys.argv[2], "w", newline="", encoding="utf-8")); w.writerow(["_row", "category"])
w.writerows([r["_row"], r["category"]] for r in rows)' data/work/find-duplicates/requests.csv "$W/planted-leak/built-from-unprotected.csv"
run 1 "leak scan of a planted leak is a hit" py "$LS" --in "$W/planted-leak" --source data/work/find-duplicates --config config/protect-personal-data.json --out "$W/planted-leak-out"
run 0 "record protect" state --stage protect-personal-data --status done --in data/work/protect-personal-data
approve protect-personal-data "The treatment of each column is as agreed and the scan is clean. Approved."
end_stage

stage data-validate
DV="$SK/data-validate/scripts/validate.py"
draft data-validate.json
run 1 "validate dry run (not ready)" py "$DV" --in data/work/protect-personal-data --out outputs/data-validate --check
confirm data-validate.json
run 1 "validate (not ready: repeated keys)" py "$DV" --in data/work/protect-personal-data --out outputs/data-validate
end_stage
py "$H/person_accepts.py" . "$TODAY" "$WHO"                     # the person accepts the repeated-key blockers
STAGE=person; end_stage; STAGE=data-validate                    # a person changes status cells and nothing else
run 0 "validate again (accepted)" py "$DV" --in data/work/protect-personal-data --out outputs/data-validate
run 0 "record data-validate" state --stage data-validate --status done --in outputs/data-validate
run 2 "promotion before the gate is approved is refused" state --promote data/work/protect-personal-data
approve data-validate "Ready, with the six repeated identifiers accepted. Approved for analysis inside the team."
run 2 "promotion of tables that were not the ones judged is refused" state --promote data/work/find-duplicates
run 0 "promote: copy to data/ready and fingerprint" state --promote data/work/protect-personal-data
decide "data-validate says ready; tables copied to data/ready"
end_stage

stage export-dataset
EX="$SK/export-dataset/scripts/export_dataset.py"
run 0 "export check, no config" py "$EX" --in data/ready --out outputs/export-dataset --check
py -c 'import json,sys; c=json.load(open(sys.argv[1], encoding="utf-8")); c["confirmed"]=False; c["personal_ok"]=False
json.dump(c, open("config/export-dataset.json", "w", encoding="utf-8"), indent=1)' "$C/export-dataset.json"
run 1 "export refused: personal columns, nobody said they may leave" py "$EX" --in data/ready --out outputs/export-dataset --config config/export-dataset.json
confirm export-dataset.json
run 0 "export" py "$EX" --in data/ready --out outputs/export-dataset --config config/export-dataset.json
printf '# Service desk tables\n\nInvented test data, prepared by the data pipeline. See data_dictionary.csv and manifest.json.\n' > outputs/export-dataset/README.md
run 0 "export again, README covered" py "$EX" --in data/ready --out outputs/export-dataset --config config/export-dataset.json
run 0 "checksums hold" py "$H/checksums.py" outputs/export-dataset/checksums.sha256
run 0 "record export" state --stage export-dataset --status done --in outputs/export-dataset
end_stage

stage data-pipeline
run 0 "readiness summary from the logs" py "$H/write_summary.py" . "$TODAY"
run 0 "final leak scan" py "$LS" --in data/work/protect-personal-data data/ready outputs logs --source data/work/find-duplicates --config config/protect-personal-data.json --out logs
run 0 "layout check: inputs unchanged" py "$SK/data-project-layout/scripts/project_layout.py" --out . --check
run 0 "pipeline close check" state --check
cat "$W/last.out"
end_stage

finish prep
