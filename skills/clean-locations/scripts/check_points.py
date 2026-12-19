#!/usr/bin/env python3
"""clean-locations, part 2: check coordinates, and test each point against the area its row claims.

  python scripts/check_points.py --in data/work/clean-locations/names --out data/work/clean-locations --config config/clean-locations.json --check
  python scripts/check_points.py --in data/work/clean-locations/names --out data/work/clean-locations --config config/clean-locations.json

--in is one CSV, or a folder (the output of match_names.py): each table with "points" in the config is checked
and every other table is copied through unchanged, so the stage folder ends with every table in it.
--check prints counts and writes <reports>/<table>.points-check.csv (every point that would be flagged; --reports
defaults to outputs/clean-locations). It writes no table and no log. Without --check the config must hold "confirmed": true. The run writes <out>/<table>.csv with
<lat>__clean, <lon>__clean and point__flag, and its rows in logs/changes.csv and logs/issues.csv (--logs names
another folder for the two logs; default logs).
No point is moved. A swapped pair is repaired only if the config says so and the swap is proved by the area.
Geometry is standard library only: ray casting on longitude and latitude. Limits: references/location-checks.md.
Exit 0 done, 1 done with blockers found, 2 could not run.
"""
import argparse, csv, datetime as dt, json, math, pathlib, re, shutil, sys

try:
    import pandas as pd
except ImportError:
    print("clean-locations could not run: pandas is not installed"); sys.exit(2)

SKILL = "clean-locations"
MISSING = {"", "na", "n/a", "nan", "null", "none", "unknown", "-", "--", "?"}
CHANGES = ["when", "skill", "table", "_row", "column", "old", "new", "rule"]
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def dictionary_personal(config):
    """Columns the shared dictionary marks personal (dictionary.json beside the config, as schema-map writes it)."""
    dic = pathlib.Path(config).parent / "dictionary.json" if config else pathlib.Path("config/dictionary.json")
    try: tables = json.loads(dic.read_text(encoding="utf-8")).get("tables", {}) if dic.is_file() else {}
    except ValueError as e: stop(f"{dic} is not readable ({e})")
    return {c.get("name") for t in tables.values() for c in t.get("columns", []) if c.get("personal") is True}


def stop(msg):
    print(f"clean-locations could not run: {msg}"); sys.exit(2)


def num(v):
    try: x = float(str(v).strip().replace(",", "."))
    except ValueError: return None
    return x if math.isfinite(x) else None


def load_areas(path, prop):
    """Boundary file -> {area name: [polygon, ...]}, each polygon a list of rings (outer first, then holes)."""
    try: gj = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e: stop(f"boundary file not readable ({e})")
    crs = str((gj.get("crs") or {}).get("properties", {}).get("name", "CRS84"))
    if not re.search(r"CRS84|4326", crs):
        stop(f"the boundary file is in {crs}, not longitude and latitude; reproject it first (that needs a geo library)")
    areas = {}
    for f in gj.get("features", []):
        name, g = (f.get("properties") or {}).get(prop), f.get("geometry") or {}
        kind = g.get("type")
        polys = [g["coordinates"]] if kind == "Polygon" else g.get("coordinates") if kind == "MultiPolygon" else None
        if name is None or polys is None: stop(f"a boundary feature has no '{prop}' property or is not a polygon")
        for ring in (r for p in polys for r in p):
            if ring[0][:2] != ring[-1][:2]: stop(f"a ring of area {name} is not closed")
            if any(abs(x) > 180 or abs(y) > 90 for x, y, *_ in ring):
                stop(f"area {name} has vertices outside longitude and latitude; the file is probably projected")
        areas.setdefault(str(name), []).extend(polys)
    return areas or stop("the boundary file has no features")


def in_ring(x, y, ring):
    """Ray casting: count the edges that a ray from the point crosses. An odd count means inside."""
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        (xi, yi), (xj, yj) = ring[i][:2], ring[j][:2]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: inside = not inside
        j = i
    return inside


def inside(x, y, polys):
    """In any part of the area, and not in one of that part's holes."""
    return any(in_ring(x, y, p[0]) and not any(in_ring(x, y, h) for h in p[1:]) for p in polys)


def metres_to(x, y, polys):
    """Rough distance from a point to the nearest edge, on a flat local grid. Good to a few percent under 100 km."""
    kx, ky, best = 111320 * math.cos(math.radians(y)), 110574, float("inf")
    for ring in (r for p in polys for r in p):
        for (x1, y1), (x2, y2) in zip((v[:2] for v in ring), (v[:2] for v in ring[1:])):
            ax, ay, bx, by = (x1 - x) * kx, (y1 - y) * ky, (x2 - x) * kx, (y2 - y) * ky
            t = max(0, min(1, -(ax * (bx - ax) + ay * (by - ay)) / (((bx - ax) ** 2 + (by - ay) ** 2) or 1)))
            best = min(best, math.hypot(ax + t * (bx - ax), ay + t * (by - ay)))
    return best


def check_point(lat_raw, lon_raw, claimed, areas, opt):
    """-> (flag, clean lat, clean lon, note). The point is kept unless it cannot be right as written."""
    if lat_raw.strip().lower() in MISSING and lon_raw.strip().lower() in MISSING: return "missing", "", "", ""
    lat, lon = num(lat_raw), num(lon_raw)
    if lat is None or lon is None: return "unreadable", "", "", "one coordinate is missing or not a number"
    as_lat, as_lon = lat_raw.strip().replace(",", "."), lon_raw.strip().replace(",", ".")      # the text kept in __clean
    if lat == 0 and lon == 0: return "zero", "", "", "0,0 is what a failed lookup writes, not a place"
    ranged = abs(lat) <= 90 and abs(lon) <= 180
    flip = abs(lon) <= 90 and abs(lat) <= 180              # would the two, swapped, be in range?
    home = areas.get(claimed) if areas is not None and claimed is not None else None
    if home is not None and flip and inside(lat, lon, home) and not (ranged and inside(lon, lat, home)):
        if opt.get("repair_swapped"): return "swapped", as_lon, as_lat, ""
        return "swapped", "", "", f"swapped, the point falls inside {claimed}; set repair_swapped to repair"
    if not ranged:
        note = "; swapped they would be in range, but nothing confirms it" if flip else ""
        return "out_of_range", "", "", "latitude is beyond 90 or longitude beyond 180" + note
    if areas is None: return "", as_lat, as_lon, ""
    found = [n for n, p in areas.items() if inside(lon, lat, p)]
    if claimed is None:
        return ("", as_lat, as_lon, "") if found else ("outside_all", as_lat, as_lon, "inside none of the areas in the boundary file")
    if home is None:
        return "unknown_area", as_lat, as_lon, "the claimed area is not in the boundary file; standardise the area name first"
    if claimed in found: return "", as_lat, as_lon, ""
    far = metres_to(lon, lat, home)
    if far <= opt.get("edge_tolerance_m", 0):
        return "near_edge", as_lat, as_lon, f"about {far:.0f} m outside {claimed}, within the tolerance"
    signs = (("longitude", -lon, lat), ("latitude", lon, -lat))
    hint = next((f"; with the sign of the {w} reversed it falls inside" for w, x, y in signs if inside(x, y, home)), "")
    where = found[0] if found else "no area"
    return "outside_area", as_lat, as_lon, f"about {far / 1000:.1f} km outside {claimed}, inside {where}{hint}; point or area label is wrong"


def merge_log(path, cols, rows, key, table, part):
    """Replace this script's rows for this table. A row seen before keeps its first `when` and its `status`."""
    old = list(csv.DictReader(open(path, newline="", encoding="utf-8"))) if path.exists() else []
    mine = lambda r: r.get("skill") == SKILL and r.get("table") == table and r.get("column") in part
    seen = {tuple(r[k] for k in key): r for r in old if mine(r)}
    for r in rows:
        prev = seen.get(tuple(r[k] for k in key))
        if prev: r.update({k: prev[k] for k in ("when", "status") if k in prev})
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows([r for r in old if not mine(r)] + rows)


def main():
    ap = argparse.ArgumentParser(description="Check coordinates and test points against their claimed areas.")
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--config", required=True); ap.add_argument("--check", action="store_true")
    ap.add_argument("--logs", default="logs"); ap.add_argument("--reports", default="outputs/clean-locations")
    a = ap.parse_args()
    src, out = pathlib.Path(a.src), pathlib.Path(a.out)
    if not src.exists(): stop(f"nothing at {src}")
    if "/data/raw/" in pathlib.Path(a.reports).resolve().as_posix() + "/": stop("--reports is inside data/raw/, which is never written to")
    if "/data/raw/" in out.resolve().as_posix() + "/": stop("--out is inside data/raw/, which is never written to")
    try: cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e: stop(f"config not readable ({e})")
    if not a.check and not confirmed(cfg):
        stop('the config does not hold "confirmed": true and their name in confirmed_by. A person sets it after reading the --check results')
    if src.is_file(): sys.exit(one(a, cfg, src, out))
    files, named = sorted(src.glob("*.csv")), cfg.get("tables") or {}
    if not files: stop(f"no CSV table in {src}")
    codes, through = [0], 0
    for f in files:                       # a stage folder: the tables with points in the config, the rest copied through
        if (named.get(f.stem) or {}).get("points"): codes.append(one(a, cfg, f, out)); continue
        through += 1
        if not a.check: out.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, out / f.name)
    print(f"tables: {len(codes) - 1} with points, {through} {'would be ' if a.check else ''}copied through unchanged")
    sys.exit(max(codes))


def one(a, cfg, src, out):
    """Check or apply one table. Returns the exit code."""
    df = pd.read_csv(src, dtype=str, keep_default_na=False)
    table, now = src.stem, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pts = ((cfg.get("tables") or {}).get(table) or {}).get("points") or stop(f"the config lists no points for table '{table}'")
    lat_c, lon_c, area_c = pts["lat"], pts["lon"], pts.get("area")
    absent = [c for c in (lat_c, lon_c, area_c) if c and c not in df.columns]
    if absent: stop(f"point columns not in {table}: {absent}")
    if "_row" not in df.columns: df.insert(0, "_row", [f"{table}:{i}" for i in range(2, len(df) + 2)])
    df = df.drop(columns=[x for x in (lat_c + "__clean", lon_c + "__clean", "point__flag") if x in df.columns])   # a re-run replaces its own
    areas = load_areas(pts["boundaries"]["file"], pts["boundaries"]["property"]) if pts.get("boundaries") else None
    personal = set(cfg.get("personal", [])) | dictionary_personal(a.config)
    mask = lambda c, v: "[changed]" if c in personal else v
    area_of = lambda i: df[area_c + "__clean"].iloc[i] if area_c + "__clean" in df.columns else df[area_c].iloc[i].strip()
    res, changes, issues, review, blockers = [], [], [], [], 0
    for i, row in enumerate(df["_row"]):
        lat_raw, lon_raw = df[lat_c].iloc[i], df[lon_c].iloc[i]
        flag, lat, lon, note = check_point(lat_raw, lon_raw, area_of(i) if area_c else None, areas, pts)
        res.append((lat, lon, flag))
        for c, raw, new in ((lat_c, lat_raw, lat), (lon_c, lon_raw, lon)):
            if new != raw:
                changes.append(dict(when=now, skill=SKILL, table=table, _row=row, column=c, old=mask(c, raw), new=mask(c, new), rule=flag))
        if flag and flag != "missing":
            review.append(dict(_row=row, lat=mask(lat_c, lat_raw), lon=mask(lon_c, lon_raw), flag=flag, note=note))
        if note:
            issues.append(dict(when=now, skill=SKILL, table=table, _row=row, column=lat_c, issue=flag, suggestion=note, status="open",
                               severity="minor" if flag == "near_edge" else "major"))
    tally = {f or "ok": [r[2] for r in res].count(f) for f in sorted({r[2] for r in res})}
    filled, off = len(df) - tally.get("missing", 0), sum(tally.get(k, 0) for k in ("outside_area", "outside_all", "swapped"))
    if filled and 100 * off / filled > 20:
        blockers += 1
        issues.append(dict(when=now, skill=SKILL, table=table, _row="*", column=lat_c, severity="blocker", status="open",
                           issue=f"outside_share: {off} of {filled} points are swapped or outside their area",
                           suggestion="check the boundary file, the column order and the coordinate system before trusting any point"))
    print(f"points {lat_c},{lon_c}: " + ", ".join(f"{k} {v}" for k, v in tally.items())
          + ("" if areas is not None else "; no boundary file, so range checks only"))
    if a.check:
        rep = pathlib.Path(a.reports); rep.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(review, columns=["_row", "lat", "lon", "flag", "note"]).to_csv(rep / f"{table}.points-check.csv", index=False)
    else:
        out.mkdir(parents=True, exist_ok=True)
        at = max(df.columns.get_loc(lat_c), df.columns.get_loc(lon_c)) + 1
        df.insert(at, "point__flag", [r[2] for r in res])
        df.insert(df.columns.get_loc(lon_c) + 1, lon_c + "__clean", [r[1] for r in res])
        df.insert(df.columns.get_loc(lat_c) + 1, lat_c + "__clean", [r[0] for r in res])
        df.to_csv(out / f"{table}.csv", index=False)
        merge_log(pathlib.Path(a.logs) / "changes.csv", CHANGES, changes, ("_row", "column", "old", "new", "rule"), table, {lat_c, lon_c})
        merge_log(pathlib.Path(a.logs) / "issues.csv", ISSUES, issues, ("_row", "column", "issue"), table, {lat_c, lon_c})
    print(("CHECK ONLY, nothing changed: " if a.check else "DONE: ")
          + f"{len(changes)} cells {'would differ' if a.check else 'differ'} from raw in __clean, {len(issues)} issues, {blockers} blockers")
    return 1 if blockers else 0


if __name__ == "__main__":
    main()
