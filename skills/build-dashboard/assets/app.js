// The page's own arithmetic. D is the embedded data (see references/data-contract.md).
// Part 1 is the estimates: keep every formula here identical to the script that made data.json.
// Part 2 draws. Nothing here reads the network or stores anything.

// ---------- 1. estimates, from the embedded aggregates ----------
const Z = { 90: 1.644854, 95: 1.959964, 99: 2.575829 }[D.meta.interval_level || 95];
const COL = D.cells ? Object.fromEntries(D.cells.columns.map((c, i) => [c, i])) : {};

// Wilson score interval for k of n. The same formula, to the letter, as the generator's.
function wilson(k, n) {
  if (!n) return { e: 0, lo: 0, hi: 0 };
  const p = k / n, d = 1 + Z * Z / n, c = (p + Z * Z / (2 * n)) / d;
  const h = Z * Math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d;
  return { e: p, lo: Math.max(0, c - h), hi: Math.min(1, c + h) };
}
// Add up every cell that matches `where`, for example {area: "East", group: "B"}. Cells only ever add.
function total(where) {
  const want = Object.entries(where || {}).filter(([, v]) => v != null && v !== "all").map(([dim, v]) => [COL[dim], D.dims[dim].values.indexOf(v)]);
  const sum = {};
  for (const r of D.cells.rows) if (want.every(([c, v]) => r[c] === v)) for (const c in COL) if (!(c in D.dims)) sum[c] = (sum[c] || 0) + r[COL[c]];
  return sum;
}
// One figure: a share (k of n, with its interval) or a count (which has none, and says why).
function estimate(m, where) {
  const s = total(where);
  if (m.kind === "share") return { ...wilson(s[m.k] || 0, s[m.n] || 0), n: s[m.n] || 0, k: s[m.k] || 0 };
  return { e: s[m.n] || 0, lo: null, hi: null, n: s[m.n] || 0 };
}
// The published confidence rule: a figure is rated by how many records it rests on and how wide its range is.
function rating(m, x) {
  if (m.kind !== "share" || !D.confidence) return null;
  const rel = D.confidence.width_scale === "relative", half = (x.hi - x.lo) / 2 / (rel ? x.e : 1);   // relative: as a share of the figure itself
  const ok = r => x.n >= r.min_n && half <= r.max_half_width;
  return ok(D.confidence.high) ? 0 : ok(D.confidence.medium) ? 1 : 2;
}
// Does this page reproduce the figures the generator worked out from the records? Returns the ones it does not.
function selfTest() {
  return (D.expect || []).filter(x => {
    const m = D.measures.find(q => q.id === x.measure), got = estimate(m, x.where);
    return ["e", "lo", "hi", "n"].some(k => x[k] != null && Math.abs(got[k] - x[k]) > 5e-5 * Math.max(1, Math.abs(x[k])));
  });
}

// ---------- 2. the page ----------
if (typeof document !== "undefined") {
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const nf = new Intl.NumberFormat("en-GB"), syn = D.meta.synthetic ? "<b>Synthetic data.</b> " : "";
  const list = (id, items) => { $(id).innerHTML = (items || []).map(x => `<li>${esc(x)}</li>`).join(""); };
  $("title").textContent = document.title = D.meta.title;
  $("subtitle").textContent = [D.meta.subtitle, "data to " + D.meta.data_to].filter(Boolean).join(" · ");
  $("syn").hidden = !D.meta.synthetic;
  $("foot").textContent = (D.meta.synthetic ? "Synthetic demonstration data. " : "") + "One file: nothing is loaded from the network.";
  $("theme").onclick = () => { const r = document.documentElement, dark = r.dataset.theme ? r.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; r.dataset.theme = dark ? "light" : "dark"; };
  if (D.publication) publication();
  if (D.cells) analyst(); else document.documentElement.classList.add("public");

  function publication() {
    const P = D.publication;
    $("pubTitle").textContent = P.title; $("pubStatement").innerHTML = syn + esc(P.statement); $("pubNote").textContent = P.note || "";
    $("pubTable").innerHTML = "<tr>" + P.columns.map(c => `<th>${esc(c)}</th>`).join("") + "</tr>" +
      P.rows.map(r => "<tr>" + r.map(v => v == null ? '<td class="supp">withheld</td>' : `<td>${esc(v)}</td>`).join("") + "</tr>").join("");
    list("pubRules", P.rules);
    if (D.cells) { $("viewWrap").hidden = false; $("fView").onchange = e => { document.documentElement.classList.toggle("public", e.target.value === "public"); scrollTo(0, 0); }; }
  }

  function analyst() {
    const V = D.view, dims = D.dims, S = { measure: D.measures[0].id }, MIN = V.min_cell || 1;
    V.filters.forEach(d => S[d] = "all");
    const M = () => D.measures.find(m => m.id === S.measure);
    const where = extra => ({ ...Object.fromEntries(V.filters.map(d => [d, S[d]])), ...extra });
    const fmt = (m, v) => m.kind === "share" ? (100 * v).toFixed(1) + "%" : nf.format(Math.round(v));
    const range = (m, x) => x.lo == null ? "" : `${fmt(m, x.lo)} to ${fmt(m, x.hi)}`;
    const small = x => x.n > 0 && x.n < MIN;
    const RATE = [["good", "● High"], ["warning", "◐ Medium"], ["critical", "○ Low"]];
    const badge = L => L == null ? "" : `<span class="rate" style="--rc:var(--${RATE[L][0]})">${RATE[L][1]}</span>`;
    const named = (d, v) => String(v).toLowerCase().startsWith(dims[d].label.toLowerCase()) ? v : `${dims[d].label} ${v}`;   // "Area East", but not "Depot Depot A"
    const scope = () => V.filters.map(d => S[d] === "all" ? `all ${dims[d].label.toLowerCase()}s` : named(d, S[d])).join(", ");
    const color = (d, v) => `var(--s${dims[d].values.indexOf(v) % 4})`;   // colour follows the thing, never its rank

    // controls: one plain select per filter, so the keyboard works without extra code
    $("filters").innerHTML = `<label>Measure <select id="f_measure">${D.measures.map(m => `<option value="${esc(m.id)}">${esc(m.label)}</option>`).join("")}</select></label>` +
      V.filters.map(d => `<label>${esc(dims[d].label)} <select id="f_${d}"><option value="all">All</option>${dims[d].values.map(v => `<option>${esc(v)}</option>`).join("")}</select></label>`).join("");
    ["measure", ...V.filters].forEach(k => $("f_" + k).onchange = e => { S[k] = e.target.value; render(); });
    $("reset").onclick = () => { V.filters.forEach(d => S[d] = "all"); S.measure = D.measures[0].id; render(); };
    document.addEventListener("click", e => { const b = e.target.closest("button[data-dim]"); if (b) { S[b.dataset.dim] = S[b.dataset.dim] === b.dataset.v ? "all" : b.dataset.v; render(); } });

    // parts that do not follow the filters, and say so
    document.querySelectorAll(".lvl").forEach(n => n.textContent = D.meta.interval_level || 95);
    list("uses", D.meta.uses); list("method", D.meta.method); list("limits", D.meta.limits); list("sources", D.meta.sources);
    $("qualityCap").innerHTML = syn + "Counts from the checks made before any figure was worked out. This section does not follow the filters.";
    $("qualityTable").innerHTML = "<tr><th>Check</th><th>Count</th><th>Of</th><th>Share</th><th class=l>Reading</th></tr>" + (D.quality || []).map(q =>
      `<tr><td>${esc(q.check)}</td><td>${nf.format(q.count)}</td><td>${nf.format(q.of)}</td><td>${q.of ? (100 * q.count / q.of).toFixed(1) + "%" : ""}</td><td class=l>${esc(q.note || "")}</td></tr>`).join("");
    if (D.confidence) $("ruleTable").innerHTML = "<tr><th>Rating</th><th class=l>All of these hold for the figure</th></tr>" + [D.confidence.high, D.confidence.medium].map((r, i) =>
      `<tr><td>${badge(i)}</td><td class=l>${nf.format(r.min_n)} or more records, and a range within ±${(100 * r.max_half_width).toFixed(0)}${D.confidence.width_scale === "relative" ? "% of the figure" : " points"}</td></tr>`).join("") + `<tr><td>${badge(2)}</td><td class=l>Anything weaker</td></tr>`;
    $("coverage").textContent = D.meta.coverage || "The intervals have not been tested against data with a known answer.";
    const failed = selfTest();
    if (failed.length) { $("selftest").hidden = false; $("selftest").textContent = `Do not use this page: ${failed.length} of its figures differ from the ones worked out from the records.`; }

    function render() {
      const m = M(), all = estimate(m, where()), per = dims[V.time], inc = new Set(per.incomplete || []);
      ["measure", ...V.filters].forEach(k => $("f_" + k).value = S[k]);
      $("scope").textContent = "· " + scope();
      const why = m.kind === "share" ? `${nf.format(all.k)} of ${nf.format(all.n)}; ${D.meta.interval_level || 95}% interval ${range(m, all)}` : (m.why_no_interval || "A full count, not an estimate.");
      $("verdict").innerHTML = (D.meta.synthetic ? "<b>Synthetic example.</b> " : "") + (all.n ? `${esc(m.label)}: <b>${fmt(m, all.e)}</b> (${esc(why)}), for ${esc(scope())}.` : "Nothing was recorded for this selection.");
      $("cards").innerHTML = D.measures.map(q => { const x = estimate(q, where()), L = rating(q, x);
        return `<div class="card"><div class="lab">${esc(q.label)}</div><div class="big">${small(x) ? "too few" : fmt(q, x.e)}</div><div class="det">${q.kind === "share" ? `${nf.format(x.k)} of ${nf.format(x.n)}<br>${range(q, x)}` : esc(q.why_no_interval || "")}</div>${badge(L)}</div>`; }).join("");

      // over time: one line for each value of the series dimension still in the selection
      const sv = S[V.series] && S[V.series] !== "all" ? [S[V.series]] : dims[V.series].values.length <= 4 ? dims[V.series].values : [null];
      const series = sv.map(v => ({ name: v == null ? "All" : v, c: v == null ? "var(--s0)" : color(V.series, v), pts: per.values.map(p => estimate(m, where({ [V.time]: p, ...(v == null ? {} : { [V.series]: v }) }))) }));
      const shade = per.values.map((p, i) => inc.has(p) ? i : -1).filter(i => i >= 0);
      const cap = `${syn}${esc(m.label)} by ${esc(per.label.toLowerCase())}, ${esc(scope())}.` + (m.kind === "share" ? ` Shading around each line is its ${D.meta.interval_level || 95}% interval.` : " " + esc(m.why_no_interval || "")) + (shade.length ? " Grey periods are incomplete: records are still arriving, so do not read them as a fall." : "");
      $("timeTitle").textContent = `${m.label} over time`; $("timeCap").innerHTML = cap; $("miniTitle").textContent = `${m.label} by ${per.label.toLowerCase()}`; $("miniCap").innerHTML = cap;
      $("timeLegend").innerHTML = series.map(s => `<span style="--c:${s.c}">${esc(s.name === "All" ? s.name : named(V.series, s.name))}</span>`).join("") + (m.kind === "share" ? '<span class="band" style="--c:var(--text)">Interval</span>' : "") + (shade.length ? '<span style="--c:var(--shade)">Incomplete</span>' : "");
      $("timeChart").innerHTML = ribbon(series, per.values, m, shade, 1100, 280); $("mini").innerHTML = ribbon(series, per.values, m, shade, 520, 220);
      $("timeTable").innerHTML = `<tr><th>${esc(per.label)}</th>` + series.map(s => `<th>${esc(s.name)}</th><th>Interval</th><th>Records</th>`).join("") + "</tr>" + per.values.map((p, i) =>
        `<tr><td>${esc(p)}${inc.has(p) ? " (incomplete)" : ""}</td>` + series.map(s => { const x = s.pts[i]; return small(x) ? '<td class="supp" colspan="3">too few to show</td>' : `<td>${fmt(m, x.e)}</td><td>${range(m, x)}</td><td>${nf.format(x.n)}</td>`; }).join("") + "</tr>").join("");

      // breakdown: a bar for the figure, a whisker for its interval, the numbers beside it
      const rd = dims[V.rows], rows = rd.values.map(v => ({ v, x: estimate(m, where({ [V.rows]: v })) })), shown = rows.filter(r => !small(r.x));
      const max = nice(Math.max(...shown.map(r => r.x.hi == null ? r.x.e : r.x.hi), 0));
      $("rowsTitle").textContent = `${m.label} by ${rd.label.toLowerCase()}`;
      $("rowsCap").innerHTML = `${syn}${esc(scope())}. Bars are the figure; thin lines are its interval. Select a name to filter the page.`;
      const tr = (label, x, cls) => `<tr class="${cls}"><td>${label}</td><td class=l>${small(x) ? `<span class="supp">fewer than ${MIN} records: not shown</span>` : dotbar(x, max, m)}</td>` +
        (small(x) ? "<td></td><td></td>" : `<td>${fmt(m, x.e)}</td><td>${range(m, x)}</td>`) + `<td>${nf.format(x.n)}</td><td>${small(x) ? "" : badge(rating(m, x))}</td></tr>`;
      $("rowsTable").innerHTML = `<tr><th>${esc(rd.label)}</th><th class=l>${esc(m.label)}</th><th>Figure</th><th>Interval</th><th>Records</th><th>Confidence</th></tr>` +
        rows.map(r => tr(`<button type="button" data-dim="${esc(V.rows)}" data-v="${esc(r.v)}" aria-pressed="${S[V.rows] === r.v}">${esc(r.v)}</button>`, r.x, S[V.rows] === r.v ? "sel" : "")).join("") + tr("All", estimate(m, where({ [V.rows]: "all" })), "total");

      // confidence: every row and series value, rated by the published rule
      const share = D.measures.find(q => q.kind === "share"), cnt = [0, 0, 0];
      if (share) {
        $("gridTitle").textContent = `Confidence in: ${share.label.toLowerCase()}`; $("gridCap").innerHTML = `${syn}By ${esc(rd.label.toLowerCase())} and ${esc(dims[V.series].label.toLowerCase())}, for the whole period.`;
        $("gridTable").innerHTML = `<tr><th>${esc(rd.label)}</th>${dims[V.series].values.map(v => `<th>${esc(v)}</th>`).join("")}</tr>` + rd.values.map(r => `<tr><td>${esc(r)}</td>` + dims[V.series].values.map(v => {
          const x = estimate(share, { [V.rows]: r, [V.series]: v }), L = rating(share, x); if (L != null) cnt[L]++; return `<td title="${nf.format(x.n)} records, ${range(share, x)}">${badge(L)}</td>`; }).join("") + "</tr>").join("");
      }
      const best = [...shown].sort((a, b) => b.x.e - a.x.e), f = [];
      if (best.length > 1) { const hi = best[0], lo = best[best.length - 1], apart = m.kind === "share" && hi.x.lo > lo.x.hi;
        f.push(`Highest: ${named(V.rows, hi.v)} at ${fmt(m, hi.x.e)}. Lowest: ${named(V.rows, lo.v)} at ${fmt(m, lo.x.e)}.` + (m.kind === "share" ? (apart ? " Their intervals do not overlap." : " Their intervals overlap, so the data does not separate them.") : "")); }
      const full = per.values.filter(p => !inc.has(p)), last = full[full.length - 1];
      if (last) { const x = estimate(m, where({ [V.time]: last })); f.push(`Latest complete ${per.label.toLowerCase()}, ${last}: ${small(x) ? "too few records to show" : fmt(m, x.e) + (x.lo == null ? "" : ` (${range(m, x)})`)}.`); }
      if (share) f.push(`Confidence: of ${cnt[0] + cnt[1] + cnt[2]} figures by ${rd.label.toLowerCase()} and ${dims[V.series].label.toLowerCase()}, ${cnt[0]} rate high, ${cnt[1]} medium and ${cnt[2]} low.`);
      const hidden = rows.length - shown.length; if (hidden) f.push(`${hidden} of ${rows.length} figures rest on fewer than ${MIN} records and are not shown.`);
      list("findings", f);
    }

    // ---------- charts, as plain SVG text ----------
    function nice(v) { if (v <= 0) return 1; const p = 10 ** Math.floor(Math.log10(v)), q = v / p; return [1, 1.5, 2, 3, 4, 5, 6, 8, 10].find(s => q <= s + 1e-9) * p; }
    function ribbon(series, labels, m, shade, W, H) {
      const l = 52, r = 70, t = 12, b = 26, n = labels.length, step = (W - l - r) / n, top = nice(Math.max(...series.flatMap(s => s.pts.filter(x => !small(x)).map(x => x.hi == null ? x.e : x.hi)), 0));
      const X = i => l + step * (i + .5), Y = v => H - b - (H - t - b) * Math.min(v, top) / top, pt = (i, v) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`;
      let s = shade.map(i => `<rect x="${X(i) - step / 2}" y="${t}" width="${step}" height="${H - t - b}" fill="var(--shade)"/>`).join("");
      for (let i = 0; i <= 4; i++) { const v = top * i / 4; s += `<line x1="${l}" x2="${W - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/><text x="${l - 6}" y="${Y(v) + 4}" text-anchor="end">${fmt(m, v)}</text>`; }
      for (const q of series) {                      // a run of drawable points; a point with too few records breaks the line
        const runs = []; let run = [];
        q.pts.forEach((x, i) => { if (small(x) || !x.n) { if (run.length) runs.push(run); run = []; } else run.push(i); }); if (run.length) runs.push(run);
        for (const g of runs) {
          if (m.kind === "share") s += `<path d="M${g.map(i => pt(i, q.pts[i].hi)).join("L")}L${[...g].reverse().map(i => pt(i, q.pts[i].lo)).join("L")}Z" fill="${q.c}" opacity=".2"/>`;
          s += `<path d="M${g.map(i => pt(i, q.pts[i].e)).join("L")}" fill="none" stroke="${q.c}" stroke-width="2" stroke-linejoin="round"/>` + (g.length === 1 ? `<circle cx="${X(g[0])}" cy="${Y(q.pts[g[0]].e)}" r="3" fill="${q.c}"/>` : "");
        }
      }
      // A name at the end of each line, level with the last point drawn. Names closer than a line of text are moved apart
      // by equal amounts, and a thin leader ties each name to the end of its own line, so a moved name is never read as the other's.
      const gap = 16, ends = series.map(q => { let i = n - 1; while (i >= 0 && (small(q.pts[i]) || !q.pts[i].n)) i--; return { q, i }; }).filter(e => e.i >= 0)
        .map(e => ({ ...e, y0: Y(e.q.pts[e.i].e), y: Y(e.q.pts[e.i].e) })).sort((a, c) => a.y - c.y);
      for (let pass = 0; pass < 8; pass++) for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < gap) { const mid = (ends[i].y + ends[i - 1].y) / 2; ends[i - 1].y = mid - gap / 2; ends[i].y = mid + gap / 2; }
      ends.forEach((e, i) => { e.y = Math.max(e.y, t + 4 + gap * i); });
      [...ends].reverse().forEach((e, i) => { e.y = Math.min(e.y, H - b - 2 - gap * i); });
      ends.forEach(({ q, i, y0, y }) => s += `<path d="M${X(i) + 3},${y0.toFixed(1)}L${W - r + 12},${y.toFixed(1)}" fill="none" stroke="${q.c}" stroke-width="1" opacity=".75"/><text class="name" x="${W - r + 16}" y="${(y + 4).toFixed(1)}">${esc(q.name)}</text>`);
      const every = Math.ceil(n / (W / 70));
      labels.forEach((lab, i) => { if (i % every === 0) s += `<text x="${X(i)}" y="${H - 8}" text-anchor="middle">${esc(lab)}</text>`;
        s += `<rect x="${X(i) - step / 2}" y="${t}" width="${step}" height="${H - t - b}" fill="transparent"><title>${esc(lab)}\n${series.map(q => `${q.name}: ${small(q.pts[i]) ? "too few to show" : fmt(m, q.pts[i].e) + (q.pts[i].lo == null ? "" : ` (${range(m, q.pts[i])})`)}`).join("\n")}</title></rect>`; });
      return `<svg viewBox="0 0 ${W} ${H}" width="${W}" role="img" aria-label="${esc(m.label)} over time${m.kind === "share" ? ", with intervals" : ""}. The numbers are in the table below.">${s}</svg>`;
    }
    function dotbar(x, max, m) {
      const W = 240, X = v => 2 + (W - 4) * Math.min(v, max) / max, whisker = x.lo == null ? "" : `<path d="M${X(x.lo)},9H${X(x.hi)}M${X(x.lo)},5V13M${X(x.hi)},5V13" stroke="var(--text)" stroke-width="1.2" fill="none"/>`;
      return `<svg viewBox="0 0 ${W} 18" width="${W}" role="img" aria-label="${fmt(m, x.e)}${x.lo == null ? "" : ", interval " + range(m, x)}"><line x1="2" x2="2" y1="0" y2="18" stroke="var(--border)"/><rect x="2" y="4" width="${Math.max(X(x.e) - 2, 1)}" height="10" rx="2" fill="var(--s0)"/>${whisker}</svg>`;
    }
    render();
  }
}
