// ArmTune dashboard. Plain DOM, no framework. Text from the database (model replies,
// assembly) is untrusted, so everything is built with textContent, never innerHTML.

const $ = (sel, root = document) => root.querySelector(sel);
const CATEGORIES = ["arithmetic", "branches", "loops", "arrays", "bits"];
const SECTIONS = ["overview", "functions", "runs", "checker"];
const state = { data: null, sort: { k: "category", dir: 1 }, fn: null, run: null };

function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid !== null && kid !== undefined && kid !== false) n.append(kid);
  return n;
}

// replaceChildren would print a null as the text "null": drop empty pieces first.
function fill(node, ...kids) {
  node.replaceChildren(...kids.flat().filter((k) => k !== null && k !== undefined && k !== false));
}

async function api(path, opts) {
  const r = await fetch(path, { credentials: "same-origin", ...opts });
  if (r.status === 401) { location.href = "/login"; throw new Error("signed out"); }
  return r;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const shortDate = (s) => (s ? `${MONTHS[Number(s.slice(5, 7)) - 1]} ${Number(s.slice(8, 10))}, ${s.slice(11, 16)}` : "");
const x = (v) => (v === null || v === undefined ? "–" : `${Number(v).toFixed(2)}×`);
const tone = (v) => (v === "proved" || v === "passed" || v === "faster" ? "ok"
  : v === "failed" || /failed|error|rejected/.test(v || "") ? "bad" : "unk");
const words = {
  passed: "verified", assemble_error: "did not assemble", rejected: "rejected", test_failed: "failed tests",
  fuzz_failed: "failed fuzzing", smt_failed: "failed the proof", timing_failed: "verified, not timed",
  no_assembly: "no assembly", verified_not_faster: "correct, not faster", no_verified: "no correct version",
  faster: "faster than -O3", unknown: "not proved", "tested-only": "tested only",
};
const chip = (v, extra = "") => el("span", { class: `chip ${tone(v)}`, text: (words[v] || v) + extra });

// ---------------------------------------------------------------- highlighting

const REG = /^(?:[xw](?:[12]?\d|30)|sp|wsp|xzr|wzr|fp|lr|v(?:[12]?\d|3[01])(?:\.\d*[bhsd])?(?:\[\d+\])?|[bhsdq](?:[12]?\d|3[01]))$/i;

function asmLine(line) {
  const out = [];
  let code = line, com = "";
  const ci = [line.indexOf(";"), line.indexOf("//")].filter((i) => i >= 0);
  if (ci.length) { const i = Math.min(...ci); code = line.slice(0, i); com = line.slice(i); }
  const lab = code.match(/^(\s*)([A-Za-z_.$][\w.$]*|\d+):/);
  if (lab) { out.push(lab[1], el("span", { class: "t-lab", text: lab[2] + ":" })); code = code.slice(lab[0].length); }
  const m = code.match(/^(\s*)(\S+)(.*)$/);
  if (m) {
    out.push(m[1], el("span", { class: m[2].startsWith(".") ? "t-dir" : "t-mn", text: m[2] }));
    if (m[2].startsWith(".")) out.push(el("span", { class: "t-dir", text: m[3] }));
    else for (const part of m[3].split(/([\s,\[\]!{}]+)/)) {
      if (!part) continue;
      if (REG.test(part)) out.push(el("span", { class: "t-reg", text: part }));
      else if (/^#/.test(part)) out.push(el("span", { class: "t-imm", text: part }));
      else if (/^[A-Za-z_.$][\w.$]*$/.test(part) && !/^(lsl|lsr|asr|ror|[us]xt[bhwx])$/i.test(part)) out.push(el("span", { class: "t-lab", text: part }));
      else out.push(part);
    }
  } else out.push(code);
  if (com) out.push(el("span", { class: "t-com", text: com }));
  return out;
}

const C_KW = /^(int|unsigned|signed|long|short|char|const|static|return|if|else|for|while|do|switch|case|break|continue|void|int32_t|uint32_t|int64_t|uint64_t|size_t|sizeof)$/;
function cLine(line) {
  if (/^\s*#/.test(line)) return [el("span", { class: "t-dir", text: line })];
  const out = [];
  const ci = line.indexOf("//");
  let code = ci >= 0 ? line.slice(0, ci) : line;
  const com = ci >= 0 ? line.slice(ci) : "";
  for (const part of code.split(/(\/\*.*?\*\/|\b\w+\b)/)) {
    if (!part) continue;
    if (part.startsWith("/*")) out.push(el("span", { class: "t-com", text: part }));
    else if (C_KW.test(part)) out.push(el("span", { class: "t-kw", text: part }));
    else if (/^\d/.test(part)) out.push(el("span", { class: "t-imm", text: part }));
    else out.push(part);
  }
  if (com) out.push(el("span", { class: "t-com", text: com }));
  return out;
}

function codeBox(title, text, lang = "asm", note = "") {
  const pre = el("pre");
  const lines = (text || "").replace(/\s+$/, "").split("\n")
    .filter((l) => lang !== "asm" || !/^\s*(\.(section|build_version|cfi_|subsections_via|p2align)|;|\/\/)/.test(l))
    .map((l) => (lang === "asm" ? l.replace(/\s+;\s*(@\w+|-- .*|=0x[0-9a-f]+|=>.*)$/i, "") : l));
  for (const l of lines) pre.append(el("span", { class: "ln" }, ...(lang === "c" ? cLine(l) : asmLine(l)), "\n"));
  return el("div", { class: "codebox" },
    el("div", { class: "codebox-head" }, el("span", { class: "label", text: title }),
      note ? el("span", { class: "label", text: note }) : null),
    pre);
}

// ---------------------------------------------------------------- navigation

function show(id) {
  if (!SECTIONS.includes(id)) id = "overview";
  for (const s of SECTIONS) $(`#${s}`).hidden = s !== id;
  document.querySelectorAll(".toc a").forEach((a) => a.setAttribute("aria-current", String(a.hash === `#${id}`)));
}
window.addEventListener("hashchange", () => { show(location.hash.slice(1)); window.scrollTo(0, 0); });

// ---------------------------------------------------------------- A1

function renderOverview() {
  const { summary: s, attempts: a, updated } = state.data;
  $("#updated").textContent = updated ? `Results as of ${updated}` : "No results database";
  if (s.best_speedup) {
    $("#best-fig").replaceChildren(Number(s.best_speedup).toFixed(2), el("small", { text: "×" }));
    $("#best-text").replaceChildren("faster than clang -O3 on ", el("code", { text: s.best_function }),
      `, proved equal for every input (run ${s.best_run}).`);
    const top = Math.max(2, Math.ceil(s.best_speedup));
    $("#best-fill").style.width = `${(100 * s.best_speedup) / top}%`;
    $("#best-tick").style.left = `${100 / top}%`;
    $("#best-max").textContent = `${top}×`;
    $("#best-tick-label").style.left = `${100 / top}%`;
    $("#best-measure").hidden = false;
  }
  const rows = [
    ["Functions in the benchmark", s.functions, "5 categories"],
    ["clang -O3 proved equal by Z3", `${s.proved_o3} / ${s.functions}`, ""],
    ["Completed agent runs", s.runs, ""],
    ["Answers that passed the fixed tests", a.tests_passed, ""],
    ["… of those actually wrong", a.wrong, a.tests_passed ? "caught by fuzzing or Z3" : ""],
  ];
  $("#spec").replaceChildren(...rows.map(([k, v, note]) =>
    el("div", {}, el("dt", { text: k }), el("dd", {}, String(v), note ? el("em", { text: note }) : null))));
}

// ---------------------------------------------------------------- A2

function renderDie() {
  const byCat = Object.fromEntries(CATEGORIES.map((c) => [c, []]));
  for (const f of state.data.functions) (byCat[f.category] ||= []).push(f);
  $("#die").replaceChildren(...CATEGORIES.map((c) => el("div", { class: "die-col" },
    el("h4", { text: c }),
    ...byCat[c].map((f) => el("button", {
      class: `cell ${tone(f.O3)}`, type: "button", "aria-pressed": String(state.fn === f.function),
      title: `${f.function}: -O3 ${words[f.O3] || f.O3}${f["why not proved"] ? " (" + f["why not proved"] + ")" : ""}`,
      onclick: () => openFunction(f.function),
    }, el("span", { text: f.function }),
      el("i", { text: f.O3 === "proved" ? (f["O3 seconds"] != null ? `${Number(f["O3 seconds"]).toFixed(1)}s` : "✓") : "–" }))))));
}

async function openFunction(name) {
  state.fn = name;
  renderDie();
  const box = $("#fn-detail");
  box.hidden = false;
  box.replaceChildren(el("p", { class: "working", text: "Loading…" }));
  const d = await (await api(`/api/function/${encodeURIComponent(name)}`)).json();
  const row = state.data.functions.find((f) => f.function === name);
  const verdicts = el("div", { class: "verdicts" },
    chip(row.O2, " at -O2"), chip(row.O3, " at -O3"),
    row["O3 seconds"] != null && row.O3 === "proved" ? el("span", { class: "chip", text: `${Number(row["O3 seconds"]).toFixed(1)} s` }) : null);
  const tryIt = row.provable ? el("button", { class: "linkish", type: "button", onclick: () => {
    $("#ck-fn").value = name;
    $("#ck-asm").value = d.clang_o3;
    location.hash = "#checker";
  }, text: "Prove clang's -O3 output in the checker →" }) : el("p", { class: "note", text: "Takes an array, so the checker cannot prove it yet." });
  fill(box,
    el("div", { class: "detail-head" }, el("span", { class: "label", text: d.category }),
      el("h3", { class: "sig", text: d.signature }), el("p", { class: "note", text: d.description })),
    verdicts,
    row["why not proved"] ? el("p", { class: "note", text: `Why not proved: ${row["why not proved"]}` }) : null,
    el("div", { class: "split" }, codeBox("The C", d.c, "c"), codeBox("clang -O3", d.clang_o3)),
    tryIt);
  box.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function renderTable() {
  const q = $("#fn-search").value.trim().toLowerCase();
  const { k, dir } = state.sort;
  const rows = state.data.functions
    .filter((f) => !q || [f.function, f.category, f.O2, f.O3, f["why not proved"]].join(" ").toLowerCase().includes(q))
    .sort((a, b) => {
      const p = a[k] ?? -1, r = b[k] ?? -1;
      return (typeof p === "number" ? p - r : String(p).localeCompare(String(r))) * dir || a.function.localeCompare(b.function);
    });
  $("#fn-table tbody").replaceChildren(...rows.map((f) => el("tr", {},
    el("td", {}, el("button", { class: "linkish mono", type: "button", text: f.function, onclick: () => openFunction(f.function) })),
    el("td", { text: f.category }),
    el("td", {}, chip(f.O2)), el("td", {}, chip(f.O3)),
    el("td", { class: "r num", text: f["O3 seconds"] != null ? `${Number(f["O3 seconds"]).toFixed(1)} s` : "–" }),
    el("td", { class: "note", text: f["why not proved"] || "" }))));
  document.querySelectorAll("#fn-table th[aria-sort]").forEach((th) => {
    const b = th.querySelector("button");
    th.setAttribute("aria-sort", b.dataset.k === k ? (dir > 0 ? "ascending" : "descending") : "none");
  });
}

// ---------------------------------------------------------------- A3

function renderRunList() {
  const runs = state.data.runs;
  if (!runs.length) { $("#runlist").replaceChildren(el("li", {}, el("p", { class: "empty", text: "No runs yet." }))); return; }
  $("#runlist").replaceChildren(...runs.map((r) => el("li", {}, el("button", {
    type: "button", "aria-pressed": String(state.run === r.id), onclick: () => openRun(r.id),
  }, el("span", { class: "rid", text: `#${r.id}` }), el("span", { class: "fn", text: r.function }),
    el("span", { class: "sp", text: r.best_speedup ? x(r.best_speedup) : "–" }),
    el("span", { class: "sub", text: `${words[r.outcome] || r.outcome || "unfinished"} · ${shortDate(r.started_at)}` })))));
}

function roundBars(rounds) {
  const passed = rounds.filter((a) => a.speedup);
  if (!passed.length) return null;
  const top = Math.max(1.2, ...passed.map((a) => a.speedup)) * 1.08;
  const rowH = 26, left = 34, right = 56, w = 560, h = rounds.length * rowH + 22;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.setAttribute("class", "bars");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Speedup per round against clang -O3");
  const sx = (v) => left + ((w - left - right) * v) / top;
  const add = (tag, attrs, text) => {
    const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text !== undefined) n.textContent = text;
    svg.append(n);
  };
  rounds.forEach((a, i) => {
    const y = i * rowH + 4;
    add("text", { x: 0, y: y + 14, "font-size": 11, "font-family": "IBM Plex Mono, monospace", fill: "var(--ink-3)" }, `R${a.round}`);
    if (a.speedup) {
      add("rect", { x: left, y, width: Math.max(1, sx(a.speedup) - left), height: rowH - 10, rx: 2,
        fill: a.speedup > 1 ? "var(--ink)" : "var(--unk)" });
      add("text", { x: sx(a.speedup) + 6, y: y + 13, "font-size": 12, "font-family": "IBM Plex Mono, monospace", fill: "var(--ink)" }, x(a.speedup));
    } else {
      add("text", { x: left, y: y + 13, "font-size": 12, "font-family": "IBM Plex Sans, sans-serif", fill: "var(--ink-3)" }, words[a.status] || a.status);
    }
  });
  add("line", { x1: sx(1), x2: sx(1), y1: 0, y2: h - 18, stroke: "var(--bad)", "stroke-dasharray": "3 3" });
  add("text", { x: sx(1), y: h - 4, "font-size": 11, "text-anchor": "middle", "font-family": "IBM Plex Mono, monospace", fill: "var(--bad)" }, "clang -O3");
  return svg;
}

async function openRun(id) {
  state.run = id;
  renderRunList();
  const box = $("#run-detail");
  box.replaceChildren(el("p", { class: "working", text: "Loading…" }));
  const d = await (await api(`/api/run/${id}`)).json();
  const r = d.run;
  const best = d.attempts.find((a) => a.round === r.best_round);
  fill(box,
    el("div", { class: "detail-head" },
      el("span", { class: "label", text: `Run #${r.id} · ${r.source} · ${r.experiment || "armtune run"}` }),
      el("h3", { class: "sig", text: r.function }),
      el("div", { class: "verdicts" }, chip(r.outcome || "unfinished"),
        el("span", { class: "chip", text: r.model }), el("span", { class: "chip", text: `${r.rounds_used ?? d.attempts.length} rounds` }),
        r.tokens ? el("span", { class: "chip", text: `${Number(r.tokens).toLocaleString()} tokens` }) : null)),
    roundBars(d.attempts),
    best && best.asm ? el("div", { class: "split" },
      codeBox(`Agent, round ${best.round}`, best.asm, "asm", best.verdict === "proved" ? "proved" : best.verdict || ""),
      d.clang_o3 ? codeBox("clang -O3", d.clang_o3) : null) : null,
    el("ol", { class: "rounds" }, ...d.attempts.map((a) => roundItem(a))));
}

function roundItem(a) {
  const body = el("div", { class: "round-body" },
    el("div", { class: "round-line" }, chip(a.status), a.verdict && a.status === "passed" ? chip(a.verdict) : null,
      a.speedup ? el("span", { class: "chip", text: `${x(a.speedup)} vs -O3` }) : null),
    a.message ? el("p", { class: "msg", text: a.message }) : null);
  const extra = el("div", { hidden: true, class: "round-body" },
    a.asm ? codeBox("Assembly", a.asm) : null,
    a.feedback ? el("p", { class: "msg" }, el("span", { class: "label", text: "Sent back  " }), a.feedback) : null,
    a.response_text ? el("details", {}, el("summary", { class: "label", text: "The model's full reply" }),
      el("pre", { class: "reply", text: a.response_text })) : null);
  const toggle = el("button", { class: "linkish", type: "button", text: "Show assembly and feedback",
    onclick: () => { extra.hidden = !extra.hidden; toggle.textContent = extra.hidden ? "Show assembly and feedback" : "Hide"; } });
  body.append(toggle, extra);
  return el("li", { class: "round" }, el("span", { class: "round-n", text: `R${a.round}` }), body);
}

// ---------------------------------------------------------------- A4

async function setupChecker() {
  const fns = state.data.functions.filter((f) => f.provable).map((f) => f.function).sort();
  $("#ck-fn").replaceChildren(...fns.map((n) => el("option", { value: n, text: n })));
  $("#ck-fn").value = fns.includes("popcount") ? "popcount" : fns[0];
  const ex = await (await api("/api/examples")).json();
  $("#examples").replaceChildren(el("span", { class: "label", text: "Try a popcount" }),
    ...ex.map((e) => el("button", { type: "button", text: e.label, onclick: () => {
      $("#ck-fn").value = "popcount";
      $("#ck-asm").value = e.asm;
    } })));
  $("#ck-go").addEventListener("click", prove);
}

async function prove() {
  const asm = $("#ck-asm").value;
  const out = $("#ck-out");
  if (!asm.trim()) { out.replaceChildren(el("div", { class: "verdict" }, el("p", { class: "empty", text: "Paste some assembly first." }))); return; }
  $("#ck-go").disabled = true;
  out.replaceChildren(el("div", { class: "verdict" }, el("p", { class: "working", text: "Proving… up to 30 seconds" })));
  try {
    const r = await api("/api/prove", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ function: $("#ck-fn").value, asm }) });
    if (r.status === 429) { out.replaceChildren(el("div", { class: "verdict" }, el("p", { text: "Another proof is running. Try again in a moment." }))); return; }
    if (!r.ok) { out.replaceChildren(el("div", { class: "verdict" }, el("p", { text: (await r.json()).detail || "Something went wrong." }))); return; }
    const v = await r.json();
    const t = tone(v.verdict);
    fill(out, el("div", { class: "verdict" },
      el("span", { class: `stamp ${t}`, text: v.verdict === "proved" ? "Proved" : v.verdict === "failed" ? "Not correct" : "No proof" }),
      el("p", { text: v.kind === "mismatch" ? "Z3 found an input where this gives a different answer from the C. "
        + "It was confirmed by evaluating both versions:" : v.explanation }),
      v.args ? el("table", { class: "cex" }, el("tbody", {},
        ...Object.entries(v.args).map(([k, val]) => el("tr", {}, el("td", { text: `input ${k}` }), el("td", { text: String(val) }))),
        el("tr", {}, el("td", { text: "the C returns" }), el("td", { text: String(v.expected) })),
        el("tr", {}, el("td", { text: "this returns" }), el("td", { text: String(v.got) })))) : null,
      el("p", { class: "limits", text: `${Number(v.seconds).toFixed(1)} s · ${v.paths[0]} path(s) through the C, ${v.paths[1]} through this` })));
  } finally {
    $("#ck-go").disabled = false;
  }
}

// ---------------------------------------------------------------- start

async function start() {
  show(location.hash.slice(1));
  state.data = await (await api("/api/overview")).json();
  renderOverview();
  renderDie();
  renderTable();
  renderRunList();
  if (state.data.runs.length) openRun((state.data.runs.find((r) => r.best_speedup) || state.data.runs[0]).id);
  await setupChecker();
  $("#fn-search").addEventListener("input", renderTable);
  document.querySelectorAll("#fn-table th button").forEach((b) => b.addEventListener("click", () => {
    state.sort = { k: b.dataset.k, dir: state.sort.k === b.dataset.k ? -state.sort.dir : 1 };
    renderTable();
  }));
}
start();
