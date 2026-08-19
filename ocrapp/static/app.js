const TYPE_COLORS = {
  header: "#9aa0a6", title: "#7c3aed", text: "#2563eb",
  references: "#d97706", table: "#0d9488", image: "#db2777",
};
const LOWCONF = 0.85;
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

function isLow(b) { return b.confidence != null && b.confidence < LOWCONF; }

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
    const c = TYPE_COLORS[b.type] || "#333";
    const low = isLow(b) ? " lowconf" : "";
    const conf = b.confidence == null ? "" :
      `<span class='conf${isLow(b) ? " bad" : ""}'>${b.confidence.toFixed(2)}</span>`;
    return `<div class='blk b-${esc(b.type)}${low}' data-id='${esc(b.id)}' data-low='${isLow(b)}'
      style='--c:${c}'><span class='tag'>${esc(b.type)}</span>
      <span class='bid' title='click to copy id'>${esc(b.id)}</span>${conf}
      ${blockContent(b, book)}</div>`;
  }).join("");

  return `<section class='pg' id='pg${page}'>
    <div class='pghdr'>Page ${page} &nbsp;
      <span style='color:#999;font-weight:400'>${width}×${height}px · ${blocks.length} blocks</span></div>
    <div class='cols'>
      <div class='scan'><div class='imgwrap'><img src='${scan_url}' loading='lazy'>
        <div class='overlay'>${boxes}</div></div></div>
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
  F.id.textContent = id;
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
  ["id", "text", "type", "lang", "script", "skip", "notes"].forEach(k => {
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
  q(".bid").forEach(el => el.addEventListener("click", e => {
    e.stopPropagation();
    navigator.clipboard?.writeText(el.textContent.trim())
      .then(() => toast("copied " + el.textContent.trim()));
  }));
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

async function main() {
  const app = document.getElementById("app");
  const books = await (await fetch("/api/books")).json();
  if (!books.length) { app.textContent = "No books in manifest."; return; }
  const slug = SLUG = books[0].slug;
  const imp = await (await fetch(`/api/books/${slug}/import`, { method: "POST" })).json();
  const n = imp.pages;

  document.getElementById("legend").innerHTML = Object.entries(TYPE_COLORS)
    .map(([t, c]) => `<span class='lg'><i style='background:${c}'></i>${t}</span>`).join("");
  document.getElementById("nav").innerHTML =
    Array.from({ length: n }, (_, i) =>
      `<a href='#pg${i + 1}'>${i + 1}</a>`).join(" ");

  const sections = [];
  for (let p = 1; p <= n; p++) {
    const data = await (await fetch(`/api/books/${slug}/pages/${p}`)).json();
    data.blocks.forEach(b => { if (b.annotation) ANN[b.id] = b.annotation; });
    sections.push(pageSection(data));
  }
  app.innerHTML = sections.join("");
  wire();
  wireEditor();
  orderedIds().forEach(paintBlock);
}

main();
