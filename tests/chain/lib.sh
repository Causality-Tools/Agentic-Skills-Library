# Shared by run_prep.sh and run_analysis.sh: sourced, never run. Every path is worked out from this file's place.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"            # tests/chain
LIB="$(cd "$HERE/../.." && pwd)"; C="$HERE/configs"; H="$HERE/hand"; FIX="$LIB/tests/fixtures"
export PYTHONDONTWRITEBYTECODE=1                                # and -B below: a run leaves no bytecode behind
PYTHON="${PYTHON:-python3}"
ASOF=2026-12-05        # the day the invented extract was taken (tests/make_fixture.py)
TODAY=2026-12-19       # the test's fixed "decided on" and "issued" day, so that two runs write the same files
WHO="A. Sample"                  # an invented person, played by the test; never a word a script refuses

py() { "$PYTHON" -B "$@"; }

begin() {  # begin <work folder>: W is the work folder, P the fresh project inside it, SK the skills as they are now.
  [ -n "$1" ] || { echo "say where to work: a folder that is new or empty"; exit 2; }
  mkdir -p "$1" || exit 2; W="$(cd "$1" && pwd)"; P="$W/project"
  case "$W/" in "$LIB"/*) echo "the work folder is inside the library: choose a folder outside it"; exit 2;; esac
  [ -z "$(ls -A "$W")" ] || { echo "$W is not empty: choose a new folder"; exit 2; }
  # The run uses its own copy of skills/, taken now: a file that appears or changes in it was written by this run,
  # whoever else is editing the library meanwhile. A script must write to the project, never beside itself.
  mkdir -p "$P" && cp -Rp "$LIB/skills" "$W/skills" || exit 2
  SK="$W/skills"; ( cd "$SK" && find . | sort ) > "$W/skills.before"
  : > "$W/exits.tsv"; : > "$W/faults.txt"; touch "$W/started"; STARTED=$SECONDS
}

receive() {  # the fixture arrives as the received files: the five data files, never truth.json
  mkdir -p "$W/received" || exit 2
  cp "$FIX"/desk.xlsx "$FIX"/events.csv "$FIX"/regions.geojson "$FIX"/requests.csv "$FIX"/sites.csv "$W/received/" || exit 2
}

fault() { echo "CHAINFAULT: $*"; echo "$*" >> "$W/faults.txt"; }

stage() { echo; echo "=== $1"; STAGE=$1; }

run() {  # run <wanted exit> <label> <command...>: the wanted code is 0 unless the step is a refusal or a blocker by design
  local want=$1 label=$2 got; shift 2                           # ("0 1" where verdict.py judges the step from its report instead)
  "$@" > "$W/last.out" 2>&1 < /dev/null; got=$?
  printf '%s\t%s\t%s\t%s\t%s\n' "$STAGE" "$label" "$want" "$got" "$*" >> "$W/exits.tsv"
  if case " $want " in *" $got "*) true;; *) false;; esac; then echo "--- $label: exit $got"; tail -3 "$W/last.out" | cut -c1-220
  else echo "--- $label: exit $got UNEXPECTED (wanted $want)"; echo "    command: $*"; tail -15 "$W/last.out"; fi
}

person() { py "$H/person.py" "$@"; }                            # sets keys in a config of the test project
decide() { echo "- $TODAY | decision | $1 | decided by $WHO" >> logs/decisions.md; }

end_stage() {  # end_stage [who else touched the logs]: the log contract, and nothing written where it does not belong
  local new odd
  py "$H/logcheck.py" . "$W/logcheck.json" "$STAGE${1:+,$1}" || fault "log contract broken during $STAGE"
  new=$( { ( cd "$SK" && find . | sort ) | comm -13 "$W/skills.before" -; ( cd "$SK" && find . -type f -newer "$W/started" ); } | sort -u )
  [ -z "$new" ] || fault "written inside skills/ during $STAGE: $(echo "$new" | tr '\n' ' ')"
  odd=$(ls outputs 2>/dev/null | while read -r d; do [ -d "$SK/$d" ] || echo "$d"; done)
  [ -z "$odd" ] || fault "outputs/ holds something that is not a skill's folder during $STAGE: $(echo "$odd" | tr '\n' ' ')"
}

finish() {  # finish <prep|analysis> [more for verdict.py]: the verdict decides the exit code
  local mode=$1 left; shift
  left=$(find "$HERE" "$SK" \( -name __pycache__ -o -name '*.pyc' \) | wc -l)
  [ "$left" -eq 0 ] || fault "$left bytecode file(s) or folder(s) left in tests/chain or in the run's skills"
  echo; py "$H/verdict.py" "$mode" "$P" --work "$W" --truth "$FIX/truth.json" --seconds $((SECONDS - STARTED)) "$@"
  exit $?
}
