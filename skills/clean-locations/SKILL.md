---
name: clean-locations
description: Checks and standardises place data in any table - place names against a reference list or a boundary file through a mapping a person confirmed, coordinates that are unreadable, out of range, swapped or at 0,0, and points that fall outside the area their row claims. Nothing is guessed and no point is moved. Use when site, branch, region or address names are spelled several ways, when latitude and longitude look wrong, or before mapping or counting by area. Not for counting or rates by area (use spatial-summary), and not for category spellings that are not places (use clean-values).
metadata:
  category: Clean
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A geolocation-validation"
---

# Clean locations

Answers: **does every place name and every point refer to a real, known place, and the one its row says?**

## When to use

- A place column must match an official list: sites, branches, depots, regions, postcodes.
- A table has latitude and longitude that will be mapped, joined to areas or measured.
- Not for counts or rates by area (`spatial-summary`). Not for finding coordinates from addresses: this skill
  checks what is there and sends nothing to an outside service.

## Needs

- The folder of the stage before (normally `data/work/clean-values/`), or one table as CSV, with a `_row` key
  (the scripts add `<table>:<source row>` if it is missing).
- For names: a table of official names, or a boundary file whose features carry them.
- For points: a boundary file (GeoJSON, longitude and latitude, polygons). Without one only range checks run.
- Python with pandas. [scripts/match_names.py](scripts/match_names.py) handles names and
  [scripts/check_points.py](scripts/check_points.py) handles coordinates, with standard-library geometry. Read
  [references/location-checks.md](references/location-checks.md) for the config keys, every flag, the limits of
  that geometry, and what a geo library adds when one is installed.
- From a person: which list is official; every line of the mapping; whether swapped points may be repaired.

## Steps

1. **Draft `config/clean-locations.json`** from [assets/clean-locations.json](assets/clean-locations.json): per
   table, the name columns with their reference, and the coordinate columns with the boundary file and the column
   that names each row's area. Leave every `mapping` empty and `repair_swapped` false.
2. **Check names.** `python scripts/match_names.py --in <stage folder> --out data/work/clean-locations/names --config
   config/clean-locations.json --check`. Nothing changes. Open `outputs/clean-locations/<table>.name-suggestions.csv`: each value that is
   not a reference name, how many rows hold it, a suggested official name and why (same after removing case and
   spacing, or closest by spelling with its score and the runner-up). No suggestion means two candidates or none.
3. **Check points.** `python scripts/check_points.py --in <stage folder> --out data/work/clean-locations --config
   config/clean-locations.json --check`. Read the counts per flag and `<table>.points-check.csv`: for `swapped`
   and `outside_area` the note says where the point really falls and how far out it is. Also count the rows that
   share exactly the same coordinates; the script does not.
4. **Ask, in one message:** show the suggested mapping as a table of value, rows, suggestion and reason, and ask the
   person to confirm or correct each line; ask what to do with values that have no suggestion; ask whether proved
   swaps may be repaired. Write the answers into the config. The person sets `"confirmed": true` with their name in
   `confirmed_by`. A yes given in words is recorded, never inferred: `data-project-layout`'s
   `scripts/record_confirmation.py --config config/clean-locations.json --by "<name>" --words "<their exact words>"`
   sets the flag and writes `confirmed_by`, `confirmed_on` and `confirmed_words` beside it.
5. **Apply names**: the step 2 command without `--check`. A name changes only if it is a key of the mapping.
6. **Apply points**: the step 3 command without `--check` and with `--in data/work/clean-locations/names`, so the
   point is tested against `<area>__clean`. Run both steps even when only one has work: a table with nothing to
   do is copied through unchanged, and the stage folder ends with every table in it.
7. **Report** counts per flag, the mapping used, and what is still open. Record the reference and boundary files,
   their dates and who confirmed the mapping in `logs/decisions.md`.

## Outputs

- `data/work/clean-locations/<table>.csv`, the tables the next stage reads (`names/` beside them is the half-way
  step): every input column, plus `<col>__clean` (an official name or blank) and `<col>__flag`: blank, `mapped`,
  `unmatched` or `missing`; and for points `<lat>__clean`, `<lon>__clean` and `point__flag`: blank,
  `missing`, `unreadable`, `zero`, `out_of_range`, `swapped`, `outside_area`, `outside_all`, `near_edge` or
  `unknown_area`. Coordinates are blank in `__clean` when they cannot be right as written (`unreadable`, `zero`,
  `out_of_range`, an unrepaired `swapped`) and kept when only the point and its label disagree.
- Check only, in `outputs/clean-locations/`: `<table>.name-suggestions.csv` (`column, value, rows, suggested, why`)
  and `<table>.points-check.csv` (`_row, lat, lon, flag, note`).
- `logs/changes.csv`: each cell where `__clean` differs from raw. `logs/issues.csv`: each flagged row (major;
  `near_edge` minor) and each blocker.

## Rules

- A name changes only through the confirmed mapping. Similar spelling is a suggestion, never a reason.
- Never move a point to fit its area, and never rename an area to fit its point. One of them is wrong; say so.
- A swap is claimed only when the swapped point falls inside the row's claimed area. Being in range is not proof.
- Never look a place up online or send names or coordinates anywhere.
- A person's home or position is personal data: list those columns under `personal` (columns marked personal
  in `config/dictionary.json` are added), and keep them out of chat.
- Never edit the reference list or the boundary file. Report what is wrong with them.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- A script exits 1: more than 5% of a name column is unmatched after the mapping, or more than 20% of points are
  swapped or outside their area. Suspect the wrong reference, swapped columns or another coordinate system.
- `check_points.py` exits 2 on the boundary file: not longitude and latitude, an open ring, or no name property.
- A value has two candidates within 0.10 of each other, or two official places share a name.
- More than 200 distinct values need mapping: standardise case and spacing with `clean-values` first.
- More than 1% of points sit at exactly the same coordinates: a default from a lookup, not real positions.

## Next

`find-duplicates` once names are standard. `spatial-summary` to count or map by area.
