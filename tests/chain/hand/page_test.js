// Runs a built dashboard's own script under node, with no browser: first its pure functions, then the whole page
// against a stand-in document that knows only the ids the page's HTML really has. Usage: node page_test.js <dashboard.html>
const fs = require("fs"), vm = require("vm");
const html = fs.readFileSync(process.argv[2], "utf8");
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
if (scripts.length !== 1) { console.log(`FAIL: ${scripts.length} script blocks`); process.exit(1); }
const code = scripts[0], ids = new Set([...html.replace(/<script>[\s\S]*<\/script>/, "").matchAll(/\bid="([^"]+)"/g)].map(m => m[1]));
let bad = 0; const fail = m => { bad++; console.log("FAIL: " + m); };

// 1. pure functions: no document at all
const pure = vm.createContext({ Intl, Math, JSON, Object, console });
vm.runInContext(code, pure);
const has = vm.runInContext("typeof D === 'object' && !!D.cells", pure);
if (has) {
  const st = vm.runInContext("JSON.stringify(selfTest())", pure);
  if (st !== "[]") fail("selfTest reports " + st); else console.log("ok: selfTest reproduces every expected figure (" + vm.runInContext("D.expect.length", pure) + ")");
  const w = vm.runInContext("JSON.stringify([wilson(0,0), wilson(0,10), wilson(10,10), wilson(3,10)])", pure); console.log("ok: wilson edge cases " + w);
  const sums = vm.runInContext("JSON.stringify(D.measures.map(m => [m.id, estimate(m, {}).n, D.dims[D.view.rows].values.reduce((a, v) => a + estimate(m, {[D.view.rows]: v}).n, 0)]))", pure);
  for (const [id, all, parts] of JSON.parse(sums)) if (all !== parts) fail(`${id}: rows add to ${parts}, total ${all}`); else console.log(`ok: ${id} breakdown rows add up to the total (${all})`);
  console.log("ok: ratings " + vm.runInContext("JSON.stringify(D.measures.map(m => rating(m, estimate(m, {}))))", pure));
}

// 2. the page, against a stand-in document
const els = {}, handlers = [];
const el = id => els[id] || (els[id] = { id, innerHTML: "", textContent: "", hidden: null, value: "", dataset: {}, classList: { set: new Set(), add(c) { this.set.add(c); }, toggle(c, on) { on ? this.set.add(c) : this.set.delete(c); } } });
const document = { title: "", documentElement: el("__root__"), getElementById: id => ids.has(id) || /^f_/.test(id) ? el(id) : (fail("the script asks for id '" + id + "', which the page does not have"), el(id)),
  querySelectorAll: () => [el("__lvl__")], addEventListener: (t, f) => handlers.push(f) };
const ctx = vm.createContext({ document, Intl, Math, JSON, Object, console, matchMedia: () => ({ matches: false }), scrollTo() {} });
try { vm.runInContext(code, ctx); } catch (e) { fail("the script threw on load: " + e.stack.split("\n").slice(0, 3).join(" | ")); }
const D = JSON.parse(vm.runInContext("JSON.stringify(D)", ctx));
const scan = when => { for (const e of Object.values(els)) for (const k of ["innerHTML", "textContent"]) if (/\bNaN\b|undefined|\[object Object\]|Infinity/.test(String(e[k]))) fail(`${when}: #${e.id} shows ${String(e[k]).match(/.{0,30}(NaN|undefined|\[object Object\]|Infinity).{0,30}/)[0]}`); };
scan("on load");
if (D.cells && els.selftest && els.selftest.hidden === false) fail("the warning banner is shown: " + els.selftest.textContent);
let steps = 0; const act = (what, f) => { try { f(); steps++; scan(what); } catch (e) { fail(`${what}: ${e.message}`); } };
if (D.cells) {
  for (const m of D.measures) act("measure " + m.id, () => els.f_measure.onchange({ target: { value: m.id } }));
  for (const d of D.view.filters) for (const v of [...D.dims[d].values, "all"]) for (const m of D.measures) act(`${d}=${v}, ${m.id}`, () => { els.f_measure.onchange({ target: { value: m.id } }); els["f_" + d].onchange({ target: { value: v } }); });
  for (const d of D.view.filters) for (const v of D.dims[d].values) act(`both filters, ${d}=${v}`, () => { D.view.filters.forEach(q => els["f_" + q].onchange({ target: { value: q === d ? v : D.dims[q].values[0] } })); });
  act("row button", () => handlers.forEach(h => h({ target: { closest: () => ({ dataset: { dim: D.view.rows, v: D.dims[D.view.rows].values[0] } }) } })));
  act("click elsewhere", () => handlers.forEach(h => h({ target: { closest: () => null } })));
  act("reset", () => els.reset.onclick());
  for (const id of ["timeChart", "mini", "rowsTable", "timeTable", "cards", "verdict", "gridTable", "ruleTable", "qualityTable", "findings"]) if (!els[id] || !els[id].innerHTML) fail("#" + id + " was left empty");
  const svg = els.timeChart.innerHTML; if ((svg.match(/<svg/g) || []).length !== (svg.match(/<\/svg>/g) || []).length || !/<path d="M[\d.,LZ ]+"/.test(svg)) fail("the time chart's SVG is not well formed");
}
act("theme", () => { els.theme.onclick(); els.theme.onclick(); });
if (D.publication) { if (!els.pubTable.innerHTML) fail("publication table empty"); if (D.cells) act("view switch", () => { els.fView.onchange({ target: { value: "public" } }); els.fView.onchange({ target: { value: "analyst" } }); }); }
if (!D.cells && !document.documentElement.classList.set.has("public")) fail("public file did not switch to the publication view");
console.log(`${process.argv[2].split("/").pop()}: ${steps} interactions run, ${Object.keys(els).length} elements written, ${bad} problems`);
process.exit(bad ? 1 : 0);
