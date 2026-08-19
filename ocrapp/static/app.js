const TYPE_COLORS = {
  header: "#9aa0a6", title: "#7c3aed", text: "#2563eb",
  references: "#d97706", table: "#0d9488", image: "#db2777",
};
// Cutoffs come from books.yaml via the page payload; these are only the
// fallback for a payload that predates the fields.
let LOWCONF = 0.85;      // on the block's average score
let LOWCONF_MIN = 0.60;  // on its worst single token — catches localized damage

const q = (s, r = document) => r.querySelectorAll(s);
let TOAST_TIMER;

function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg; t.classList.add("show");
  clearTimeout(TOAST_TIMER);
  TOAST_TIMER = setTimeout(() => t.classList.remove("show"), 1200);
}

// Escapes quotes too, so esc() is safe in attribute context as well as text.
function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function renderTable(md) {
  const rows = md.trim().split("\n").filter(r => r.trim().startsWith("|"));
  const cells = [];
  for (const r of rows) {
    const parts = r.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim());
    if ([...parts.join("")].every(ch => "-: ".includes(ch))) continue;
    cells.push(parts);
  }
  if (!cells.length) return `<pre>${esc(md)}</pre>`;
  return "<table class='ocrtable'>" +
    cells.map(row => "<tr>" + row.map(c => `<td>${esc(c)}</td>`).join("") + "</tr>")
      .join("") + "</table>";
}

function blockContent(b, book) {
  if (b.type === "image") {
    const m = /\(([^)]+)\)/.exec(b.content);
    if (!m) return "";
    return `<img class='ocrimg' src='/api/books/${book}/img/${b.page}/${esc(encodeURIComponent(m[1]))}'>`;
  }
  if (b.type === "table") return renderTable(b.content);
  if (b.type === "title") {
    return `<div class='ttl'>${esc(b.content.replace(/^#+\s*/, "").trim())}</div>`;
  }
  return `<div class='bd' data-ocr='${esc(b.content)}'>${esc(b.content)}</div>`;
}

// Either score can condemn a block: a low average means the whole block is
// shaky, a low minimum means one word is wrong however clean the rest reads.
function isLow(b) {
  return (b.confidence != null && b.confidence < LOWCONF)
    || (b.confidence_min != null && b.confidence_min < LOWCONF_MIN);
}

// The served record by block id, so changing a threshold can re-flag what is
// already rendered without refetching or duplicating the isLow() rule -- and so
// the editor rail can show derived fields (footnotes) without a second store.
const SCORES = {};

// Footnote reconciliation, surfaced because it is otherwise invisible: OCR drops
// markers (a marker over a Devanagari matra is eaten), so a note can end up with
// nothing citing it and vice versa. Neither side is guessed -- both are flagged.
function fnBadge(b) {
  const orphan = (b.footnote_refs || []).filter(r => !r.target).length;
  if (orphan) {
    return `<span class='fnwarn' title='marker with no footnote on this page'>` +
      `\u26a0 ${orphan} unlinked</span>`;
  }
  if (b.footnote_n != null && (b.footnote_markers || []).length === 0) {
    return `<span class='fnwarn' title='footnote with no marker citing it'>\u26a0 no marker</span>`;
  }
  return "";
}

// A jump target carrying the *other* block's id. Deliberately `data-fn` and not
// `data-id`: wire() binds hover+click to every [data-id], and these chips sit
// inside a .blk that already has one, so reusing it would double-fire.
function fnChip(label, target, title) {
  if (!target) return `<span class='fnx' title='${esc(title)}'>${esc(label)}</span>`;
  return `<a class='fnl' data-fn='${esc(target)}' title='${esc(title)}'>${esc(label)}</a>`;
}

// The footnote map, under the block text. Both directions of the same relation:
// a body block lists the notes it cites, a note lists the blocks citing it.
function fnLinks(b) {
  if (b.footnote_refs) {
    const seen = new Set();
    const items = b.footnote_refs.filter(r => {
      const k = r.n + ":" + (r.target || "");   // one chip per note, not per marker
      return !seen.has(k) && seen.add(k);
    }).map(r => fnChip(
      "\u00b7 " + r.n + (r.target ? " \u2192 " + r.target : " \u2192 (no footnote)"),
      r.target,
      r.target ? "jump to footnote " + r.n : "OCR found no footnote " + r.n + " in this column"));
    // fnChip() escapes label and title; r.target/r.n never reach markup raw.
    if (items.length) return `<div class='fnmap'>footnotes: ${items.join(" ")}</div>`;
  }
  if (b.footnote_n != null) {
    const n = esc(b.footnote_n);
    const cites = (b.footnote_markers || []).map(
      id => fnChip(id, id, "jump to the block citing footnote " + n));
    const body = cites.length ? cites.join(" ")
      : `<span class='fnx' title='no marker for this footnote survived OCR'>(no referencing block)</span>`;
    return `<div class='fnmap'>footnote ${n} cited by: ${body}</div>`;
  }
  return "";
}

// The footnote panel in the editor rail. Read-only: this is derived from OCR
// geometry, not a human annotation, so it is never saved back.
function paintFnPanel(id) {
  if (!F.fnWrap) return;
  const b = SCORES[id] || {};
  const rows = [];
  if (b.footnote_refs) {
    const seen = new Set();
    for (const r of b.footnote_refs) {
      const k = r.n + ":" + (r.target || "");
      if (seen.has(k)) continue;          // one row per note, not per marker
      seen.add(k);
      rows.push(r.target
        ? `<div class='edfnr'>marker ${esc(r.n)} \u2192 ${fnChip(r.target, r.target, "jump to footnote " + r.n)}</div>`
        : `<div class='edfnr'>marker ${esc(r.n)} \u2192 <span class='fnx'>no footnote found</span></div>`);
    }
  }
  if (b.footnote_n != null) {
    const cites = (b.footnote_markers || []);
    rows.push(`<div class='edfnr'>footnote ${esc(b.footnote_n)} cited by:</div>`);
    rows.push(cites.length
      ? cites.map(c => `<div class='edfnr'>${fnChip(c, c, "jump to the citing block")}</div>`).join("")
      : `<div class='edfnr'><span class='fnx'>no referencing block</span></div>`);
  }
  F.fnWrap.hidden = rows.length === 0;
  F.fn.innerHTML = rows.join("");
  wireFnLinks(F.fn);
}

// Jump links, in the text pane and in the editor rail alike.
function wireFnLinks(root) {
  root.querySelectorAll(".fnl").forEach(el => el.addEventListener("click", e => {
    e.stopPropagation();   // the enclosing .blk would otherwise select itself
    const t = document.querySelector(`.blk[data-id="${CSS.escape(el.dataset.fn)}"]`);
    if (!t) return toast("not on this page");
    select(el.dataset.fn);
    t.scrollIntoView({ behavior: "smooth", block: "center" });
  }));
}

function inView(el) {
  const r = el.getBoundingClientRect();
  return r.top >= 0 && r.bottom <= innerHeight;
}

function pageSection(data) {
  const { book, page, width, height, scan_url, blocks } = data;
  const boxes = blocks.map(b => {
    const [x0, y0, x1, y1] = b.box;
    const L = x0 / width * 100, T = y0 / height * 100;
    const W = (x1 - x0) / width * 100, H = (y1 - y0) / height * 100;
    const c = TYPE_COLORS[b.type] || "#333";
    const low = isLow(b) ? " lowconf" : "";
    return `<div class='bx${low}' data-id='${esc(b.id)}' title='${esc(b.id)} · ${esc(b.type)}'
      style='left:${L.toFixed(2)}%;top:${T.toFixed(2)}%;width:${W.toFixed(2)}%;
      height:${H.toFixed(2)}%;--c:${c}'><span class='bxt'>${esc(b.id)} · ${esc(b.type)}</span></div>`;
  }).join("");

  const ordered = [...blocks].sort((a, b) => a.reading_order - b.reading_order);
  const rblocks = ordered.map(b => {
    SCORES[b.id] = b;
    const c = TYPE_COLORS[b.type] || "#333";
    const low = isLow(b) ? " lowconf" : "";
    // Show the minimum alongside the average only when it is what tripped the
    // flag, so an otherwise-clean block explains why it is marked.
    const minBad = b.confidence_min != null && b.confidence_min < LOWCONF_MIN;
    const conf = b.confidence == null ? "" :
      `<span class='conf${isLow(b) ? " bad" : ""}'>${b.confidence.toFixed(2)}${
        minBad ? ` <span class='cmin' title='worst token in this block'>↓${
          b.confidence_min.toFixed(2)}</span>` : ""}</span>`;
    return `<div class='blk b-${esc(b.type)}${low}' data-id='${esc(b.id)}' data-low='${isLow(b)}'
      style='--c:${c}'><span class='tag'>${esc(b.type)}</span>
      <span class='bid' title='click to copy id'>${esc(b.id)}</span>${conf}${fnBadge(b)}
      ${blockContent(b, book)}${fnLinks(b)}</div>`;
  }).join("");

  return `<section class='pg' id='pg${page}'>
    <div class='pghdr'>Page ${page} &nbsp;
      <span style='color:#999;font-weight:400'>${width}×${height}px · ${blocks.length} blocks</span></div>
    <div class='cols'>
      <div class='scan'><div class='imgwrap'><img src='${scan_url}' loading='lazy'>
        <div class='overlay'>${boxes}</div></div></div>
      <div class='grip' data-grip='scan' title='drag to resize'></div>
      <div class='ocr'>${rblocks}</div>
    </div></section>`;
}

// ── editor ──────────────────────────────────────────────────────────────────
const ANN = {};          // block id -> annotation record
let SLUG = null;
let SEL = null;          // selected block id

const UNIT_TYPES = ["mula", "commentary", "translation", "transcription",
  "reference"];
const F = {};            // cached field elements, filled in wire()

function annotated(a) {
  // "Touched by a human" — a pre-filled default alone must not mark a block.
  return !!(a && (a.text || a.unit_type || a.language || a.notes || a.skip));
}

function paintBlock(id) {
  const a = ANN[id] || {};
  q(`.blk[data-id="${CSS.escape(id)}"]`).forEach(el => {
    el.classList.toggle("ann", annotated(a));
    el.classList.toggle("skip", !!a.skip);
    if (a.text) el.querySelector(".bd") && (el.querySelector(".bd").textContent = a.text);
  });
}

function select(id) {
  SEL = id;
  q(".sel").forEach(e => e.classList.remove("sel"));
  q(`[data-id="${CSS.escape(id)}"]`).forEach(e => e.classList.add("sel"));
  const a = ANN[id] || {};
  document.body.classList.add("editing");
  document.getElementById("editor").hidden = false;
  // Reset (or a full drag-collapse) leaves the rail at 0px; showing a
  // zero-width editor would strand the selection with nothing to edit.
  if (parseFloat(getComputedStyle(document.documentElement)
    .getPropertyValue("--edw")) < 120) setEd(320);
  F.id.textContent = id;
  paintFnPanel(id);
  // Assign via .value only — annotation text is user-controlled and must
  // never be interpolated into markup. Guarded by test_editor_static.py.
  F.text.value = a.text ?? "";
  F.text.placeholder = ocrTextOf(id);
  F.type.value = a.unit_type ?? "";
  F.lang.value = a.language ?? "";
  F.script.value = a.script ?? "";
  F.skip.checked = !!a.skip;
  F.notes.value = a.notes ?? "";
}

function closeEditor() {
  SEL = null;
  q(".sel").forEach(e => e.classList.remove("sel"));
  document.body.classList.remove("editing");
  document.getElementById("editor").hidden = true;
}

function ocrTextOf(id) {
  const el = document.querySelector(`.blk[data-id="${CSS.escape(id)}"] .bd`);
  return el ? el.dataset.ocr ?? el.textContent : "";
}

async function saveField(patch) {
  if (!SEL) return;
  const id = SEL;
  ANN[id] = { ...(ANN[id] || {}), ...patch };
  paintBlock(id);
  const r = await fetch(`/api/books/${SLUG}/blocks/${encodeURIComponent(id)}`, {
    method: "PUT",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(patch),
  });
  if (r.ok) { ANN[id] = await r.json(); toast("saved"); paintBlock(id); }
  else toast("save failed");
}

function orderedIds() {
  return [...q(".blk")].map(e => e.dataset.id);
}

function move(delta) {
  const ids = orderedIds();
  if (!ids.length) return;
  const i = SEL ? ids.indexOf(SEL) : -1;
  select(ids[Math.min(ids.length - 1, Math.max(0, i + delta))] ?? ids[0]);
}

function typing(e) {
  const t = e.target;
  return t && (t.tagName === "TEXTAREA" || t.tagName === "INPUT"
    || t.tagName === "SELECT" || t.isContentEditable);
}

function wireEditor() {
  ["id", "text", "type", "lang", "script", "skip", "notes", "fn", "fnWrap"].forEach(k => {
    F[k] = document.getElementById("ed" + k[0].toUpperCase() + k.slice(1));
  });
  document.getElementById("edClose").onclick = closeEditor;

  // Autosave: text/notes on blur (not every keystroke), selects on change.
  F.text.addEventListener("blur", () => saveField({ text: F.text.value || null }));
  F.notes.addEventListener("blur", () => saveField({ notes: F.notes.value }));
  F.type.addEventListener("change", () => saveField({ unit_type: F.type.value || null }));
  F.lang.addEventListener("change", () => saveField({ language: F.lang.value || null }));
  F.script.addEventListener("change", () => saveField({ script: F.script.value || null }));
  F.skip.addEventListener("change", () => saveField({ skip: F.skip.checked }));

  document.addEventListener("keydown", e => {
    if (e.key === "Escape") {
      // Esc inside a field returns to navigation; Esc in navigation closes.
      if (typing(e)) { e.target.blur(); return; }
      closeEditor(); return;
    }
    // Every shortcut below is guarded: without this, typing "s" into the text
    // area would toggle skip instead of typing an s.
    if (typing(e) || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "j") { e.preventDefault(); move(1); }
    else if (e.key === "k") { e.preventDefault(); move(-1); }
    else if (e.key === "s" && SEL) {
      e.preventDefault();
      F.skip.checked = !F.skip.checked;
      saveField({ skip: F.skip.checked });
    } else if (e.key === "Enter" && SEL) { e.preventDefault(); F.text.focus(); }
    else if (/^[1-5]$/.test(e.key) && SEL) {
      e.preventDefault();
      const v = UNIT_TYPES[+e.key - 1];
      F.type.value = v;
      saveField({ unit_type: v });
    }
  });
}

// Re-apply the low-confidence flag to everything already rendered. Cheaper and
// less disruptive than refetching, and it keeps the badge honest after a save.
function repaintConfidence() {
  q(".blk").forEach(el => {
    const s = SCORES[el.dataset.id];
    if (!s) return;
    const low = isLow(s);
    el.classList.toggle("lowconf", low);
    el.dataset.low = String(low);
    const conf = el.querySelector(".conf");
    if (!conf) return;
    conf.classList.toggle("bad", low);
    const minBad = s.confidence_min != null && s.confidence_min < LOWCONF_MIN;
    let badge = conf.querySelector(".cmin");
    if (minBad && !badge) {
      badge = document.createElement("span");
      badge.className = "cmin";
      badge.title = "worst token in this block";
      badge.textContent = " ↓" + s.confidence_min.toFixed(2);
      conf.appendChild(badge);
    } else if (!minBad && badge) badge.remove();
  });
  q(".bx").forEach(el => {
    const s = SCORES[el.dataset.id];
    if (s) el.classList.toggle("lowconf", isLow(s));
  });
  // The filter dims by the flag, so a live filter must be re-evaluated too.
  const on = document.getElementById("tgLowconf").checked;
  q(".blk").forEach(b => b.classList.toggle("dim", on && b.dataset.low !== "true"));
  q(".bx").forEach(b => b.classList.toggle("dim", on && !b.classList.contains("lowconf")));
}

function wireThresholds() {
  const avg = document.getElementById("thrAvg");
  const min = document.getElementById("thrMin");
  avg.value = LOWCONF;
  min.value = LOWCONF_MIN;
  document.getElementById("thrSave").onclick = async () => {
    const body = { lowconf_avg: +avg.value, lowconf_min: +min.value };
    const r = await fetch(`/api/books/${SLUG}/thresholds`, {
      method: "PUT",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) { toast("save failed — must be 0–1"); return; }
    const saved = await r.json();
    LOWCONF = saved.lowconf_avg;
    LOWCONF_MIN = saved.lowconf_min;
    avg.value = LOWCONF;
    min.value = LOWCONF_MIN;
    repaintConfidence();
    toast(`cutoffs saved · ${q(".blk.lowconf").length} flagged`);
  };
}

// ── pane sizing ─────────────────────────────────────────────────────────────
// One pair of CSS vars on :root drives every page's columns and the editor
// rail, so a drag or a reset applies to the whole document at once.
const R = document.documentElement.style;

function setScan(frac) {
  frac = Math.min(0.85, Math.max(0, frac));
  R.setProperty("--scanw", (frac * 100).toFixed(2) + "%");
  localStorage.scanw = frac;
}

function setEd(px) {
  px = Math.min(innerWidth - 240, Math.max(0, Math.round(px)));
  R.setProperty("--edw", px + "px");
  localStorage.edw = px;
}

// Pointer events, not mouse: one code path covers trackpad and touch, and
// setPointerCapture keeps the drag alive over the iframe-free overlay boxes.
function drag(el, onMove) {
  el.addEventListener("pointerdown", e => {
    e.preventDefault();
    el.setPointerCapture(e.pointerId);
    el.classList.add("on");
    const move = ev => onMove(ev);
    const up = () => {
      el.classList.remove("on");
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerup", up);
    };
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerup", up);
  });
}

function wirePanes() {
  if (localStorage.scanw) setScan(+localStorage.scanw);
  if (localStorage.edw) setEd(+localStorage.edw);

  // Every page renders its own grip; each one resizes the shared column split,
  // measured against its own .cols row so the maths is local to the drag.
  q(".grip[data-grip='scan']").forEach(g => drag(g, ev => {
    const row = g.parentElement.getBoundingClientRect();
    setScan((ev.clientX - row.left) / row.width);
  }));

  const eg = document.createElement("div");
  eg.className = "grip edgrip";
  eg.title = "drag to resize the editor";
  document.body.appendChild(eg);
  drag(eg, ev => setEd(innerWidth - ev.clientX));

  document.getElementById("paneReset").onclick = () => {
    setScan(1 / 3);
    setEd(0);
    closeEditor();
  };
}

function wire() {
  q("[data-id]").forEach(el => {
    const id = el.dataset.id;
    el.addEventListener("mouseenter",
      () => q(`[data-id="${id}"]`).forEach(e => e.classList.add("hl")));
    el.addEventListener("mouseleave",
      () => q(`[data-id="${id}"]`).forEach(e => e.classList.remove("hl")));
    // Scroll the counterpart pane only, never the element clicked — moving
    // what is under the cursor is the jump this used to have. Off-screen only,
    // so a counterpart already in view stays where it is.
    el.addEventListener("click", () => {
      select(id);
      const other = [...q(`[data-id="${id}"]`)].find(e => e !== el);
      if (other && !inView(other)) {
        other.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  });
  wireFnLinks(document);
  q(".bid").forEach(el => el.addEventListener("click", e => {
    e.stopPropagation();
    navigator.clipboard?.writeText(el.textContent.trim())
      .then(() => toast("copied " + el.textContent.trim()));
  }));
  wireThresholds();
  document.getElementById("tgBoxes").onchange = e =>
    q(".overlay").forEach(o => o.classList.toggle("hide", !e.target.checked));
  document.getElementById("tgLabels").onchange = e =>
    q(".overlay").forEach(o => o.classList.toggle("labels", e.target.checked));
  document.getElementById("tgLowconf").onchange = e => {
    const on = e.target.checked;
    q(".blk").forEach(b => b.classList.toggle("dim", on && b.dataset.low !== "true"));
    q(".bx").forEach(b => b.classList.toggle("dim", on && !b.classList.contains("lowconf")));
  };
}

// Pages all live in one scroll, so nav is a jump control: it scrolls to an
// anchor, and an observer feeds the current page back into the input.
function wireNav(n) {
  const box = document.getElementById("navPage");
  const prev = document.getElementById("navPrev");
  const next = document.getElementById("navNext");
  document.getElementById("navMax").textContent = n;
  box.max = n;

  const sync = p => {
    box.value = p;
    prev.disabled = p <= 1;
    next.disabled = p >= n;
  };
  const go = p => {
    p = Math.min(n, Math.max(1, p | 0));
    document.getElementById("pg" + p)?.scrollIntoView({ behavior: "smooth" });
    sync(p);
  };
  prev.onclick = () => go(+box.value - 1);
  next.onclick = () => go(+box.value + 1);
  // `change` not `input`: typing "12" fires input at "1" and would jump twice.
  box.onchange = () => go(+box.value);
  box.onkeydown = e => { if (e.key === "Enter") go(+box.value); };

  // Current page = the last one whose top has passed under the bar, i.e. the
  // page you are actually reading. "Topmost visible" fails at the end of the
  // document: the final page is shorter than the viewport and can never reach
  // the top, so it would never be reported. Bottomed-out scroll pins to n.
  const current = () => {
    const secs = [...q(".pg")];
    let p = 1;
    for (let i = 0; i < secs.length; i++) {
      const r = secs[i].getBoundingClientRect();
      // Normal case: this page's top has passed under the bar. Trailing case:
      // pages near the document end can never reach the bar (the scroll bottoms
      // out first), so a page also counts once it occupies most of the viewport.
      if (r.top <= 47 || r.top < innerHeight * 0.5) p = i + 1;
    }
    return p;
  };
  // ponytail: scroll listener, not IntersectionObserver — reads N rects per
  // frame. Fine at book scale; revisit if a page count makes it drop frames.
  let raf = 0;
  addEventListener("scroll", () => {
    if (raf) return;
    raf = requestAnimationFrame(() => { raf = 0; sync(current()); });
  }, { passive: true });
  sync(1);
}

async function main() {
  const app = document.getElementById("app");
  const books = await (await fetch("/api/books")).json();
  if (!books.length) { app.textContent = "No books in manifest."; return; }
  const slug = SLUG = books[0].slug;
  document.getElementById("bookView").href = `/preview/${slug}/`;
  const imp = await (await fetch(`/api/books/${slug}/import`, { method: "POST" })).json();
  const n = imp.pages;

  document.getElementById("legend").innerHTML = Object.entries(TYPE_COLORS)
    .map(([t, c]) => `<span class='lg'><i style='background:${c}'></i>${t}</span>`).join("");

  const sections = [];
  for (let p = 1; p <= n; p++) {
    const data = await (await fetch(`/api/books/${slug}/pages/${p}`)).json();
    // Adopt the manifest's cutoffs before rendering, since pageSection() flags
    // blocks as it builds them.
    if (data.lowconf_avg != null) LOWCONF = data.lowconf_avg;
    if (data.lowconf_min != null) LOWCONF_MIN = data.lowconf_min;
    data.blocks.forEach(b => { if (b.annotation) ANN[b.id] = b.annotation; });
    sections.push(pageSection(data));
  }
  app.innerHTML = sections.join("");
  wire();
  wirePanes();
  wireNav(n);
  wireEditor();
  orderedIds().forEach(paintBlock);
}

main();
