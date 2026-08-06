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
  return `<div class='bd'>${esc(b.content)}</div>`;
}

function isLow(b) { return b.confidence != null && b.confidence < LOWCONF; }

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

function wire() {
  q("[data-id]").forEach(el => {
    const id = el.dataset.id;
    el.addEventListener("mouseenter",
      () => q(`[data-id="${id}"]`).forEach(e => e.classList.add("hl")));
    el.addEventListener("mouseleave",
      () => q(`[data-id="${id}"]`).forEach(e => e.classList.remove("hl")));
    el.addEventListener("click", () => {
      const other = [...q(`[data-id="${id}"]`)].find(e => e !== el);
      if (other) other.scrollIntoView({ behavior: "smooth", block: "center" });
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
  const slug = books[0].slug;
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
    sections.push(pageSection(data));
  }
  app.innerHTML = sections.join("");
  wire();
}

main();
