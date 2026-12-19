#!/usr/bin/env python3
"""Assigns records to areas and to a square grid, then counts by area and by cell with rates. Standard library only.

Run: python scripts/spatial_summary.py --in <table.csv> --areas <areas.geojson> --area-key <property> --out outputs/spatial-summary
         (--lat <col> --lon <col> | --area-col <column that already holds the area key>)
         [--grid-m 5000] [--value <numeric column to sum>] [--population <csv> --pop-key <col> --pop-col <col>] [--per 1000]
         [--min-count 5] [--classes 5] [--breaks <breaks.json to reuse>] [--centre <lat,lon>] [--assigned <row-level csv>]
         [--config <file>] [--check]

Points are tested against area boundaries in longitude and latitude, as the boundary file defines them.
Distances, the grid and areas in square km use a Lambert azimuthal equal-area projection of a sphere, in metres.
Summary rows are (area, cell) parts, so the cells of an area add up to it exactly and no point changes area.
--check prints the counts and writes nothing. Exit 0 done, 1 done with unassigned rows, 2 could not run.
"""
import argparse, csv, json, math, pathlib, sys

R = 6371007.2                                                        # radius of the sphere with the Earth's surface area, metres
DEFAULTS = dict(lat=None, lon=None, area_col=None, grid_m=None, value=None, population=None, pop_key=None, pop_col=None, per=1000,
                min_count=5, classes=5, breaks=None, centre=None, assigned=None, level=0.95)
NONE = "(not assigned)"


def stop(msg):
    print(f"could not run: {msg}"); sys.exit(2)


def projector(lat0, lon0):
    p0, l0 = math.radians(lat0), math.radians(lon0)

    def to_m(lon, lat):
        p, dl = math.radians(lat), math.radians(lon) - l0
        k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(dl)))
        return R * k * math.cos(p) * math.sin(dl), R * k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(dl))

    def to_ll(x, y):
        rho = math.hypot(x, y)
        if rho == 0: return lon0, lat0
        c = 2 * math.asin(min(1.0, rho / (2 * R)))
        lat = math.asin(math.cos(c) * math.sin(p0) + y * math.sin(c) * math.cos(p0) / rho)
        lon = l0 + math.atan2(x * math.sin(c), rho * math.cos(p0) * math.cos(c) - y * math.sin(p0) * math.sin(c))
        return round(math.degrees(lon), 6), round(math.degrees(lat), 6)
    return to_m, to_ll


def inside(x, y, rings):
    """Even-odd ray casting over every ring, so holes count out. A point on a shared edge lands in exactly one area."""
    c = False
    for ring in rings:
        j = len(ring) - 1
        for i in range(len(ring)):
            (xi, yi), (xj, yj) = ring[i][:2], ring[j][:2]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
            j = i
    return c


def ring_km2(ring, to_m):
    """Area of one ring: edges are cut into steps of at most 0.01 degrees, projected, then the shoelace sum."""
    pts = []
    for (x1, y1), (x2, y2) in zip([p[:2] for p in ring[:-1]], [p[:2] for p in ring[1:]]):
        n = max(1, math.ceil(max(abs(x2 - x1), abs(y2 - y1)) / 0.01))
        pts += [to_m(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n)]
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2e6


def poisson_limits(k, alpha):
    """Exact limits for the mean of a Poisson count, by bisection on its distribution."""
    def cdf(n, mu):
        return sum(math.exp(-mu + i * math.log(mu) - math.lgamma(i + 1)) for i in range(n + 1)) if mu > 0 else 1.0

    def solve(f, target):                                            # f falls as mu rises
        lo, hi = 0.0, k + 12 * math.sqrt(k + 1) + 20
        for _ in range(60):
            mid = (lo + hi) / 2; lo, hi = (mid, hi) if f(mid) > target else (lo, mid)
        return (lo + hi) / 2
    return (solve(lambda mu: cdf(k - 1, mu), 1 - alpha / 2) if k > 0 else 0.0), solve(lambda mu: cdf(k, mu), alpha / 2)


def class_breaks(values, k):
    """Quantile breaks: classes of equal size over the positive values, each break cut down to three significant
    figures so the legend states exactly the numbers used. A value joins the class of the last break it reaches."""
    v = sorted(x for x in values if x and x > 0); k = min(k, len(set(v)))   # never more classes than distinct values
    cut = lambda x: round(math.floor(x / 10 ** (math.floor(math.log10(x)) - 2) + 1e-9) * 10 ** (math.floor(math.log10(x)) - 2), 10)
    return sorted({cut(v[len(v) * i // k]) for i in range(1, k)}) if v else []


def labels(b):
    return [f"under {b[0]:,g}"] + [f"{lo:,g} to under {hi:,g}" for lo, hi in zip(b, b[1:])] + [f"{b[-1]:,g} and over"] if b else []


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--areas"); ap.add_argument("--area-key"); ap.add_argument("--config"); ap.add_argument("--check", action="store_true")
    for k in DEFAULTS: ap.add_argument("--" + k.replace("_", "-"))
    a = vars(ap.parse_args()); cfg = dict(DEFAULTS)
    try:
        if a["config"]: cfg.update(json.loads(pathlib.Path(a["config"]).read_text(encoding="utf-8")))
        cfg.update({k: v for k, v in a.items() if v is not None and k in (*DEFAULTS, "areas", "area_key")})
        gj = json.loads(pathlib.Path(cfg["areas"]).read_text(encoding="utf-8"))
        with open(a["src"], newline="", encoding="utf-8-sig") as f: rows = list(csv.DictReader(f))
        saved = json.loads(pathlib.Path(cfg["breaks"]).read_text(encoding="utf-8")) if cfg["breaks"] else {}
        pop = {}
        if cfg["population"]:
            with open(cfg["population"], newline="", encoding="utf-8-sig") as f: pairs = [(r[cfg["pop_key"]].strip(), float(r[cfg["pop_col"]])) for r in csv.DictReader(f)]
            pop = dict(pairs)
            if len(pop) < len(pairs): stop(f"the population table repeats an area key ({len(pairs)} rows, {len(pop)} areas): give one row per area")
    except Exception as e: stop(f"{type(e).__name__}: {e}")
    out = pathlib.Path(a["out"]); key, by_name, size = cfg["area_key"], cfg["area_col"], float(cfg["grid_m"] or 0)
    if "data/raw" in out.resolve().as_posix() + "/": stop("refusing to write inside data/raw/")
    if not rows or not (by_name or (cfg["lat"] and cfg["lon"])): stop("needs rows, and either --lat and --lon or --area-col")
    for c in (by_name, cfg["lat"], cfg["lon"], cfg["value"]):
        if c and c not in rows[0]: stop(f"no column '{c}'")
    areas = {}
    for ft in gj.get("features", []):
        g = ft.get("geometry") or {}; name = str((ft.get("properties") or {}).get(key, "")).strip()
        polys = [g["coordinates"]] if g.get("type") == "Polygon" else g.get("coordinates", []) if g.get("type") == "MultiPolygon" else []
        if not name or not polys or name in areas: stop(f"every area needs a unique '{key}' and a polygon; problem at '{name}'")
        xs = [p[0] for poly in polys for p in poly[0]]; ys = [p[1] for poly in polys for p in poly[0]]
        areas[name] = dict(polys=polys, box=(min(xs), min(ys), max(xs), max(ys)), feature=ft)
    if not areas: stop("no areas in the boundary file")
    names = sorted(areas); boxes = [areas[n]["box"] for n in names]
    mid = lambda lo, hi: round((min(b[lo] for b in boxes) + max(b[hi] for b in boxes)) / 2, 2)       # middle of the areas' extent
    lat0, lon0 = [float(v) for v in str(cfg["centre"]).split(",")] if cfg["centre"] else (mid(1, 3), mid(0, 2))
    to_m, to_ll = projector(lat0, lon0)
    for n in names: areas[n]["km2"] = sum(ring_km2(p[0], to_m) - sum(ring_km2(h, to_m) for h in p[1:]) for p in areas[n]["polys"])
    stem, per, least, alpha = pathlib.Path(a["src"]).stem, float(cfg["per"]), int(cfg["min_count"]), 1 - float(cfg["level"])
    status, assigned, parts, sums = {}, [], {}, {}
    for i, r in enumerate(rows, 2):
        area, cell, st = NONE, "", "assigned"
        if by_name:
            area = r[by_name].strip() if r[by_name].strip() in areas else NONE
            if area == NONE: st = "area name not in the boundary file"
        if cfg["lat"]:
            try: lat, lon = float(r[cfg["lat"]]), float(r[cfg["lon"]]); good = abs(lat) <= 90 and abs(lon) <= 180
            except ValueError: good = False
            if not good: st = st if by_name else "coordinate missing or out of range"
            else:
                if not by_name:
                    hits = [n for n in names if areas[n]["box"][0] <= lon <= areas[n]["box"][2] and areas[n]["box"][1] <= lat <= areas[n]["box"][3] and any(inside(lon, lat, p) for p in areas[n]["polys"])]
                    area, st = (hits[0], "assigned" if len(hits) == 1 else "inside overlapping areas, first taken") if hits else (NONE, "outside every area")
                if size: x, y = to_m(lon, lat); cell = f"{math.floor(x / size)}_{math.floor(y / size)}"
        status[st] = status.get(st, 0) + 1
        assigned.append(dict(_row=r.get("_row") or f"{stem}:{i}", area=area, cell=cell, status=st))
        try: v = float(r[cfg["value"]]) if cfg["value"] else 0.0
        except ValueError: v = 0.0
        parts[(area, cell)] = parts.get((area, cell), 0) + 1; sums[(area, cell)] = sums.get((area, cell), 0.0) + v
    count = {n: sum(c for (ar, _), c in parts.items() if ar == n) for n in names + [NONE]}
    total = {n: sum(c for (ar, _), c in sums.items() if ar == n) for n in names + [NONE]}
    unassigned = count[NONE]; no_pop = [n for n in names if pop and n not in pop]
    table = []
    for n in names:
        k, p, km2 = count[n], pop.get(n), areas[n]["km2"]; lo, hi = poisson_limits(k, alpha) if p else (None, None)
        table.append(dict(area=n, count=k, value_sum=round(total[n], 3) if cfg["value"] else "", population=p if p is not None else "", rate=round(per * k / p, 4) if p else "",
                          lower=round(per * lo / p, 4) if p else "", upper=round(per * hi / p, 4) if p else "", per=per if p else "",
                          area_km2=round(km2, 2), per_km2=round(k / km2, 4), small="yes" if 0 < k < least else ""))
    measure = "rate" if pop else "per_km2"                           # a map of unequal areas shows a rate or a density, never a raw count
    ab, made = saved.get("areas", {}).get("breaks") if saved else None, saved.get("areas", {})
    if ab is not None and (made.get("measure"), made.get("per")) != (measure, per if pop else None):
        stop(f"--breaks were made for {made.get('measure')} (per {made.get('per')}), not for {measure} (per {per if pop else None}); make new breaks for this measure")
    if ab is None: ab = class_breaks([t[measure] for t in table if t[measure] != "" and not t["small"]], int(cfg["classes"]))
    for t in table: t["class"] = "" if t["small"] or t[measure] == "" else sum(t[measure] >= b for b in ab)
    cells, cell_tot = [], {}
    for (ar, c), k in parts.items():
        if c: cell_tot[c] = cell_tot.get(c, 0) + k
    madec = saved.get("cells") or {}; cb = madec.get("breaks") if size and madec.get("grid_m") else None   # breaks saved with no grid are not cell breaks
    if cb is not None and madec["grid_m"] != size: stop(f"--breaks were made for a grid of {madec['grid_m']:g} m, not {size:g} m; make new breaks for this grid")
    if cb is None: cb = class_breaks([k for k in cell_tot.values() if k >= least], int(cfg["classes"]))
    for (ar, c), k in sorted(parts.items()):
        if not c: continue
        cells.append(dict(cell=c, area=ar, count=k, value_sum=round(sums[(ar, c)], 3) if cfg["value"] else "", cell_count=cell_tot[c],
                          cell_parts=sum(1 for (_, c2) in parts if c2 == c), small="yes" if k < least else ""))
    adds_up = sum(count.values()) == len(rows) and all(sum(k for (ar, _), k in parts.items() if ar == n) == count[n] for n in count) and sum(cell_tot.values()) == sum(c["count"] for c in cells)
    stray = sorted(set(pop) - set(names))
    print(f"rows {len(rows)}; assigned {len(rows) - unassigned}; not assigned {unassigned}; areas {len(names)}; areas with no rows {sum(1 for n in names if not count[n])}; "
          f"areas with no population {len(no_pop)}; population rows matching no area {len(stray)}")
    for st, k in sorted(status.items()): print(f"  {st}: {k}")
    print(f"projection: Lambert azimuthal equal-area, sphere, centred {lat0},{lon0}; grid {size:g} m; cells {len(cell_tot)}; cell parts {len(cells)}; "
          f"parts add up to areas {'yes' if adds_up else 'NO'}; small areas {sum(1 for t in table if t['small'])}")
    if a["check"]: print("check only: nothing written"); sys.exit(1 if unassigned else 0)

    def write(name, recs, cols):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(recs)
    out.mkdir(parents=True, exist_ok=True)
    cols = ["area", "count", "value_sum", "population", "rate", "lower", "upper", "per", "area_km2", "per_km2", "small", "class"]
    write("areas.csv", table + [dict(area=NONE, count=unassigned, value_sum=round(total[NONE], 3) if cfg["value"] else "")], cols)
    feats = [dict(type="Feature", properties={key: t["area"], **{c: t[c] for c in cols[1:]}}, geometry=areas[t["area"]]["feature"]["geometry"]) for t in table]
    (out / "areas.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=feats)), encoding="utf-8")
    if size:
        write("cells.csv", cells, ["cell", "area", "count", "value_sum", "cell_count", "cell_parts", "small"])
        sq = []
        for c, k in sorted(cell_tot.items()):
            ix, iy = (int(v) for v in c.split("_")); ring = [to_ll((ix + dx) * size, (iy + dy) * size) for dx, dy in ((0, 0), (1, 0), (1, 1), (0, 1), (0, 0))]
            props = {"cell": c, "count": k, "per_km2": round(k / (size / 1000) ** 2, 4), "small": "yes" if k < least else "", "class": "" if k < least else sum(k >= b for b in cb)}
            sq.append(dict(type="Feature", properties=props, geometry=dict(type="Polygon", coordinates=[ring])))
        (out / "cells.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=sq)), encoding="utf-8")
    rule = "classes of equal size over units at or above the minimum count; a value joins the class of the last break it reaches; reuse these breaks for every map of the same measure"
    brk = dict(rule=rule, areas=dict(measure=measure, per=per if pop else None, breaks=ab, labels=labels(ab)), cells=dict(measure="count", grid_m=size or None, breaks=cb, labels=labels(cb)))
    (out / "breaks.json").write_text(json.dumps(brk, indent=1), encoding="utf-8")
    method = dict(input=a["src"], areas=cfg["areas"], join_key=key, projection="Lambert azimuthal equal-area on a sphere of radius 6371007.2 m", centre_lat=lat0, centre_lon=lon0,
                  grid_m=size or None, rows=len(rows), status=status, areas_without_population=no_pop, population_rows_matching_no_area=len(stray), parts_add_up=adds_up,
                  min_count=least, interval="exact Poisson" if pop else None, cell_id="column_row of the grid, counted from the projection centre")
    (out / "method.json").write_text(json.dumps(method, indent=1), encoding="utf-8")
    if cfg["assigned"]:
        if "data/raw" in pathlib.Path(cfg["assigned"]).resolve().as_posix(): stop("refusing to write inside data/raw/")
        pathlib.Path(cfg["assigned"]).parent.mkdir(parents=True, exist_ok=True)
        with open(cfg["assigned"], "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["_row", "area", "cell", "status"]); w.writeheader(); w.writerows(assigned)
    print(f"wrote areas.csv ({len(table) + 1} rows), areas.geojson, breaks.json, method.json" + (f", cells.csv ({len(cells)} rows), cells.geojson" if size else "") + f"; not assigned {unassigned}")
    sys.exit(1 if unassigned else 0)


if __name__ == "__main__":
    main()
