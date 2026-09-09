const TYPE_COLORS = {
  header: "#9aa0a6", title: "#7c3aed", text: "#2563eb",
  references: "#0891b2", table: "#64748b", image: "#db2777",
};
// Cutoffs come from books.yaml via the page payload; these are only the
// fallback for a payload that predates the fields.
let LOWCONF = 0.85;      // on the block's average score
let LOWCONF_MIN = 0.60;  // on its worst single token — catches localized damage

const q = (s, r = document) => r.querySelectorAll(s);
let TOAST_TIMER;

// Book-wide counts, recomputed client-side (see computeTotals()) from
// SCORES/ANN -- the same data already resident for the rail -- rather than
// fetched from /summary. Every mutation repaints this alongside the rail, so
// the header scoreboard can never go stale the way a once-per-load fetch did.
let TOTALS = {};
let SCORE_FILTER = null;

const SCORE_KINDS = [
  ["fn", "refs", "orphaned markers and uncited notes"],
  ["low", "low conf", "blocks the OCR is unsure of"],
  ["edited", "edited", "blocks you have changed"],
  ["unreviewed", "unreviewed", "pages not yet stamped"],
];

// A cleared category renders at zero in a done state rather than disappearing:
// a count that vanishes when cleared destroys the evidence of progress and
// reappears confusingly when a later edit reintroduces the issue.
function paintScore(totals) {
  const el = document.getElementById("score");
  if (!el) return;
  el.innerHTML = SCORE_KINDS.map(([k, label, tip]) => {
    const n = totals[k] || 0;
    const on = SCORE_FILTER === k ? " on" : "";
    return `<button class="sc${n ? "" : " zero"}${on}" data-kind="${k}"
      title="${esc(tip)} — click to filter" aria-pressed="${SCORE_FILTER === k}"
      >${esc(label)} <span class="scn">${n}</span></button>`;
  }).join("");
}

function wireScore() {
  const el = document.getElementById("score");
  if (!el) return;
  el.addEventListener("click", e => {
    const btn = e.target.closest(".sc");
    if (!btn) return;
    const kind = btn.dataset.kind;
    SCORE_FILTER = SCORE_FILTER === kind ? null : kind;
    paintScore(TOTALS);
    paintRail();
  });
}

// Recomputed client-side from SCORES/ANN -- the same predicates the rail's
// issueRows() uses -- rather than refetched from /summary. Every block is
// already resident in the frontend, so this is cheaper than a fetch and,
// more importantly, removes the second source of truth: a refetch can still
// disagree with the rail for the length of one round trip, which is this
// bug in a subtler form.
function computeTotals() {
  const t = { total: 0, fn: 0, low: 0, edited: 0, unreviewed: 0 };
  for (const b of Object.values(SCORES)) {
    t.total++;
    if (isLow(b)) t.low++;
    const f = fnCounts(b);
    if (f.orphan || f.uncited) t.fn++;
    if (annotated(ANN[b.id])) t.edited++;
  }
  for (let p = 1; p <= RAIL_N; p++) if (!isReviewed(p)) t.unreviewed++;
  return t;
}

function wireMenu() {
  const btn = document.getElementById("menuBtn");
  const menu = document.getElementById("menu");
  if (!btn || !menu) return;
  const setOpen = open => {
    menu.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
  };
  btn.addEventListener("click", () => setOpen(menu.hidden));
  document.addEventListener("click", e => {
    if (!menu.hidden && !menu.contains(e.target) && e.target !== btn) setOpen(false);
  });
}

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
    const m = /\(([^)]+)\)/.exec(b.ocr_content);
    if (!m) return "";
    return `<img class='ocrimg' src='/api/books/${book}/img/${b.page}/${esc(encodeURIComponent(m[1]))}'>`;
  }
  if (b.type === "table") return renderTable(b.ocr_content);
  if (b.type === "title") {
    return `<div class='ttl'>${esc(b.ocr_content.replace(/^#+\s*/, "").trim())}</div>`;
  }
  // Both versions, so the block list itself verifies the fix: you see the
  // correction in place against the scan, without leaving the page. Only
  // edited blocks pay this cost -- everything else renders exactly as before.
  const fix = (ANN[b.id] || {}).human_edited_content;
  const ocr = b.ocr_content || "";
  if (fix && fix !== ocr) {
    return `<div class='bd bd-ocr' data-ocr='${esc(ocr)}'>${esc(ocr)}</div>
      <div class='bd bd-fix'>${esc(fix)}</div>`;
  }
  return `<div class='bd' data-ocr='${esc(ocr)}'>${esc(ocr)}</div>`;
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
//
// The two failure modes live here, in one place. The badge renders them and the
// page rail counts them, so they must not be restated: a second copy drifts the
// moment one side's rule is edited, and a block would then disagree with its own
// rail row.
function fnCounts(b) {
  return {
    orphan: (b.footnote_refs || []).filter(r => !r.target).length,
    uncited: b.footnote_n != null && (b.footnote_markers || []).length === 0 ? 1 : 0,
  };
}

// The one definition of "a human must look at this block". Both machine-found
// problems, never the human's own progress: a shaky score and a footnote link
// that never resolved are equally actionable, and a block with either one is not
// "clean". needsAttn() below is exactly this rule aggregated per page, and the
// two must not diverge -- a block the text pane calls clean while its rail row
// counts it as a problem is the bug this replaces.
function needsWork(b) {
  const f = fnCounts(b);
  return isLow(b) || f.orphan > 0 || f.uncited > 0;
}

// Which kind, for the colour channel: red is a score, amber is a broken link,
// and a block can legitimately be both.
function workKind(b) {
  const f = fnCounts(b);
  const low = isLow(b), fn = f.orphan > 0 || f.uncited > 0;
  return low && fn ? "both" : low ? "low" : fn ? "fn" : "";
}

// Re-stamp the work classes on an element already rendered, so a threshold
// change moves the marker without a refetch. Kept beside workKind() rather than
// inlined at the two call sites, which would drift the class names apart.
function setWorkClass(el, b) {
  const kind = workKind(b);
  el.classList.toggle("work", !!kind);
  for (const k of ["low", "fn", "both"]) el.classList.toggle("w-" + k, kind === k);
  el.dataset.work = String(!!kind);
  // The split bar is a real element, so a threshold change that flips a block
  // into or out of `both` has to add or remove it -- a class toggle alone would
  // leave a stale bar behind. Text pane only: the scan overlay draws its own
  // border and has no bar to keep in sync.
  if (!el.classList.contains("blk")) return;
  const bar = el.querySelector(":scope > .wbar");
  if (kind === "both" && !bar) {
    const s = document.createElement("span");
    s.className = "wbar";
    el.prepend(s);
  } else if (kind !== "both" && bar) bar.remove();
}

function fnBadge(b) {
  const { orphan, uncited } = fnCounts(b);
  if (orphan) {
    return `<span class='fnwarn' title='marker with no footnote on this page'>` +
      `<span class='ico i-triangle-alert'></span> ${orphan} unlinked</span>`;
  }
  if (uncited) {
    return `<span class='fnwarn' title='footnote with no marker citing it'>` +
      `<span class='ico i-triangle-alert'></span> no marker</span>`;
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

  const host = document.getElementById("edLinks");
  if (host) {
    host.textContent = "";
    // A link the overlay flagged: the id now names a different block than the
    // one that was linked. The human re-pairs it; the app does not guess.
    const stale = new Set((b.footnote_refs || [])
      .filter(r => r.stale).map(r => r.target));
    linksOf(id).forEach(l => {
      const row = addLinkRow(l);
      if (stale.has(l.target)) {
        row.classList.add("stale");
        row.title = "this block changed since the link was made — re-check it";
      }
    });
  }
}

// Manual footnote links. The human works from the body block and pastes the
// id of the note it cites -- ids are click-to-copy in both panes, so a note
// two pages back is as reachable as one in view. N is never typed: it is read
// from the pasted note and shown read-only.
function linksOf(id) {
  return (ANN[id] && ANN[id].footnote_links) || [];
}

function addLinkRow(link) {
  const row = document.createElement("div");
  row.className = "edlink";
  const inp = document.createElement("input");
  inp.className = "edlink-id";
  inp.placeholder = "paste footnote block id";
  inp.value = link ? link.target : "";
  if (link && link.target_hash) row.dataset.hash = link.target_hash;
  const num = document.createElement("span");
  num.className = "edlink-n";
  num.textContent = link ? "[^" + link.n + "]" : "";
  const del = document.createElement("button");
  del.className = "edlink-del";
  del.textContent = "−";
  del.title = "remove this link and its marker";
  row.append(inp, num, del);
  document.getElementById("edLinks").append(row);
  inp.addEventListener("change", () => resolveLink(row));
  del.addEventListener("click", () => removeLink(row));
  return row;
}

// A pasted id is only a link if it names a footnote. Rejecting is better than
// guessing: a wrong pairing is worse than no pairing, and silently accepting
// a body block's id would put a marker on text that never had one.
function resolveLink(row) {
  const inp = row.querySelector(".edlink-id");
  const num = row.querySelector(".edlink-n");
  // Block ids are lowercase by construction (mint_id), so a pasted id that
  // only differs in case is the same id -- typing "Kalikapurana-..." should
  // not read as a different block. Anything else stays a genuine miss.
  const id = inp.value.trim().toLowerCase();
  if (id !== inp.value.trim()) inp.value = id;
  const b = SCORES[id];
  // A rejected row keeps no label, so mark it: the toast fades and would
  // otherwise leave a row that looks half-linked with no reason showing.
  row.classList.remove("bad");
  if (!id) return;
  if (!b) { row.classList.add("bad"); return toast("no block with that id on a loaded page"); }
  if (b.type !== "references" || b.footnote_n == null) {
    row.classList.add("bad");
    return toast("that block is not a numbered footnote");
  }
  num.textContent = "[^" + b.footnote_n + "]";
  // Pin the target's content hash so a later re-OCR that moves block ids is
  // detectable rather than silent (spec 3.2).
  row.dataset.hash = b.content_hash || "";
  // Provisional position: the app knows the number, not the place. Appending
  // at the end and letting the human move it beats guessing a position.
  if (!F.text.value) F.text.value = SCORES[SEL].parsed_content;
  F.text.value = F.text.value.trimEnd() + "[^" + b.footnote_n + "]";
  commitLinks();
  // The marker is in the block but not yet in the right place -- flag it as
  // a follow-up. A plain, clearable toggle: nothing else sets this.
  F.flagged.checked = true;
  saveField({ flagged: true });
}

// Removes the occurrence-th (0-based) "[^n]" token from text, left to right.
// A pure string op so two rows sharing the same N can be tested without a
// DOM: token stripping must hit the token belonging to THIS row, not just
// the first one with a matching number. No-op if that occurrence isn't
// there (e.g. the human already deleted it by hand) -- scanning blind would
// otherwise strip a different row's token instead.
function stripNthToken(text, n, occurrence) {
  const token = "[^" + n + "]";
  let from = 0;
  for (let i = 0; i <= occurrence; i++) {
    const at = text.indexOf(token, from);
    if (at === -1) return text;
    if (i === occurrence) return text.slice(0, at) + text.slice(at + token.length);
    from = at + token.length;
  }
  return text;
}

function removeLink(row) {
  const n = (row.querySelector(".edlink-n").textContent.match(/\d+/) || [])[0];
  // Which same-numbered row this is, read while the row is still in the DOM
  // -- removing it first would make every row after it look one earlier.
  const siblings = [...document.querySelectorAll("#edLinks .edlink")];
  const sameN = siblings.filter(r =>
    (r.querySelector(".edlink-n").textContent.match(/\d+/) || [])[0] === n);
  const occurrence = sameN.indexOf(row);
  row.remove();
  // Strip the token too. Left behind, it would out-number the refs list and
  // _with_markers() would abandon every marker in the block.
  if (n) F.text.value = stripNthToken(F.text.value, n, occurrence);
  commitLinks();
}

function commitLinks() {
  const links = [...document.querySelectorAll("#edLinks .edlink")].map(r => {
    const l = {
      target: r.querySelector(".edlink-id").value.trim(),
      n: Number((r.querySelector(".edlink-n").textContent.match(/\d+/) || [0])[0]),
    };
    if (r.dataset.hash) l.target_hash = r.dataset.hash;
    return l;
  }).filter(l => l.target && l.n);
  saveField({
    footnote_links: links.length ? links : null,
    human_edited_content: F.text.value || null,
  });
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

// inView() asks "does the whole element fit"; this asks "can I see any of it".
// The right question when the element may be taller than the window.
function onScreen(el) {
  const r = el.getBoundingClientRect();
  return r.bottom > 0 && r.top < innerHeight;
}

function pageSection(data) {
  const { book, page, width, height, scan_url, blocks } = data;
  const boxes = blocks.map(b => {
    const [x0, y0, x1, y1] = b.box;
    const L = x0 / width * 100, T = y0 / height * 100;
    const W = (x1 - x0) / width * 100, H = (y1 - y0) / height * 100;
    const c = TYPE_COLORS[b.type] || "#333";
    const low = isLow(b) ? " lowconf" : "";
    // The scan pane knew only about confidence, so a dangling footnote was
    // invisible here while the text pane flagged it. Same work kind, both panes.
    const work = needsWork(b) ? ` work w-${workKind(b)}` : "";
    return `<div class='bx${low}${work}' data-id='${esc(b.id)}' title='${esc(b.id)} · ${esc(b.type)}'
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
        minBad ? ` <span class='cmin' title='worst token in this block'><span
          class='ico i-arrow-down'></span>${b.confidence_min.toFixed(2)}</span>` : ""}</span>`;
    const kind = workKind(b);
    const work = kind ? ` work w-${kind}` : "";
    // Only the both-problems case needs a real element for its split bar; the
    // single-problem cases are one inset box-shadow in CSS.
    const wbar = kind === "both" ? `<span class='wbar'></span>` : "";
    return `<div class='blk b-${esc(b.type)}${low}${work}' data-id='${esc(b.id)}'
      data-low='${isLow(b)}' data-work='${!!kind}'
      style='--c:${c}'>${wbar}<span class='tag'>${esc(b.type)}</span>
      <span class='bid' title='click to copy id'>${esc(b.id)}</span>${conf}${fnBadge(b)}
      <button class='edbtn' data-edit='${esc(b.id)}' title='edit this block'><span
        class='ico i-pencil'></span>Edit</button>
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
const ANN = {};          // block id -> stored human annotation. Counted.
const PRE = {};          // block id -> defaults_for() guess. Displayed, never counted.
let SLUG = null;
let SEL = null;          // selected block id

const UNIT_TYPES = ["mula", "commentary", "translation", "transcription",
  "reference"];
const F = {};            // cached field elements, filled in wire()

function annotated(a) {
  // "Touched by a human" — a pre-filled default alone must not mark a block.
  // Holds because ANN carries only stored records; prefills live in PRE, and
  // update() drops any value that merely echoes the machine's guess.
  return !!(a && (a.human_edited_content || a.unit_type || a.language || a.notes || a.skip));
}

// What the editor form shows: the human's value where there is one, the
// machine's suggestion otherwise. Only the ANN half ever counts as an edit.
function view(id) { return { ...PRE[id], ...ANN[id] }; }

// ── inferred-value provenance ───────────────────────────────────────────────
// Which fields the machine guessed, and whether a human has signed off. A
// confirmation is a human act but NOT an edit, so it lives outside annotated().
const GUESSABLE = ["unit_type", "script", "skip"];

function confirmedOf(id) { return (ANN[id] || {}).confirmed || []; }

// Vetted two ways: explicitly confirmed, or overridden -- changing a value
// scrutinises it as surely as agreeing with it does.
function vetted(id, f) {
  return confirmedOf(id).includes(f) || f in (ANN[id] || {});
}

function prefilledFields(id) {
  return GUESSABLE.filter(f => f in (PRE[id] || {}));
}

// Which guesses actually ASSERT something, as opposed to filling a slot.
// Every block gets a `script` (two possible values, read straight off the text)
// and a `skip` (false unless it is a header), so treating those as claims would
// mark 100% of blocks -- a signal that is always on carries no information.
// What is left is the 20% a reviewer should actually look at:
//   skip: true       "this is a running head, keep it out of the corpus"
//   unit_type        "this block plays this semantic role"
function assertedFields(id) {
  const pre = PRE[id] || {};
  return prefilledFields(id).filter(f => f === "unit_type" || (f === "skip" && pre.skip));
}

// A block needs attention while any asserted guess on it is still unvetted.
function unvettedCount(id) {
  return assertedFields(id).filter(f => !vetted(id, f)).length;
}

const INF_BTN = [["unit_type", "infType"], ["script", "infScript"],
                 ["skip", "infSkip"]];

// Per-field provenance icons. Sparkles marks a machine-guessed field, a plain
// diamond one already vetted -- shape as well as colour, so the state survives
// greyscale, with the aria-label carrying it in words. Teal is provenance;
// amber means low confidence and green means human-edited.
function paintInfIcons(id) {
  for (const [field, btnId] of INF_BTN) {
    const el = document.getElementById(btnId);
    if (!el) continue;
    const guessed = field in (PRE[id] || {});
    el.hidden = !guessed;
    if (!guessed) continue;
    const ok = vetted(id, field);
    const overridden = field in (ANN[id] || {});
    el.classList.toggle("ok", ok);
    // The icon is a CSS mask (see --icon-* in app.css) and carries no text, so
    // aria-label is the only thing a screen reader has to go on.
    if (!el.firstChild) el.appendChild(Object.assign(document.createElement("span"),
                                                     { className: "ico" }));
    el.setAttribute("aria-label", `${field}: ${ok ? "inferred, vetted" : "inferred, not yet confirmed"}`);
    el.title = overridden
      ? "inferred by the machine, then overridden by you"
      : ok ? "inferred by the machine, confirmed by you — click to un-confirm"
           : "inferred by the machine, not yet confirmed — click to confirm";
    // An overridden field is already vetted; un-confirming it would be a no-op.
    el.disabled = overridden;
  }
}

function paintBlock(id) {
  const a = ANN[id] || {};
  const v = view(id);
  q(`.blk[data-id="${CSS.escape(id)}"]`).forEach(el => {
    // The pencil marks human work, so it reads ANN. `skip` greys a block out
    // and must honour the header prefill too, so it reads the merged view.
    el.classList.toggle("ann", annotated(a));
    el.classList.toggle("skip", !!v.skip);
    el.classList.toggle("flagged", !!(ANN[id] && ANN[id].flagged));
    // Inferred-value marker. Keyed to asserted guesses only -- every block has
    // a script and a skip prefill, so marking those would flag all 261 blocks
    // in the fixture and mean nothing.
    const guesses = assertedFields(id).length;
    el.classList.toggle("inf", guesses > 0);
    el.classList.toggle("inf-open", guesses > 0 && unvettedCount(id) > 0);
    // blockContent() is the sole producer of the .bd/.bd-ocr/.bd-fix markup
    // (also what makes ocrTextOf()'s selector safe). A first-time save has
    // no .bd-fix to patch yet, and a cleared save must remove a stale one --
    // both are shape changes, so re-render via the one producer rather than
    // hand-patch a second copy of its branching.
    const b = SCORES[id];
    if (b) {
      const old = [...el.querySelectorAll(".bd, .bd-ocr, .bd-fix")];
      const tmp = document.createElement("template");
      tmp.innerHTML = blockContent(b, SLUG);
      old[0]?.before(...tmp.content.childNodes);
      old.forEach(n => n.remove());
    }
  });
}

// Both sides of a footnote link already render their counterparts as .fnl
// chips (body block -> notes, note -> citing blocks), so the rendered text
// pane is the link index; no second lookup table to keep in sync.
function linkedIds(id) {
  const blk = document.querySelector(`.blk[data-id="${CSS.escape(id)}"]`);
  return blk ? [...blk.querySelectorAll(".fnl")].map(a => a.dataset.fn) : [];
}

// Selection is reading, not editing: highlight the block and its footnote
// links, and leave the editor alone. Clicking a block used to force the editor
// open, which made the app unusable for actually reading the book. Opening is
// now always explicit -- the hover Edit button, or Enter on a selection.
function select(id) {
  // Selecting onto another page while editing would leave SEL pointing at a
  // block with no box, since every other .pg is hidden. Every caller that can
  // cross a page boundary (j/k, n/N, footnote chips, rail jumps) routes through
  // here, so one guard covers them all. The editor stays open when the target
  // is on the page being edited.
  const blk = document.querySelector(`.blk[data-id="${CSS.escape(id)}"]`);
  if (editing() && blk && !blk.closest(".pg")?.classList.contains("editing")) {
    closeEditor(true);
  }
  SEL = id;
  q(".sel").forEach(e => e.classList.remove("sel"));
  q(".lnk").forEach(e => e.classList.remove("lnk", "flash"));
  q(`[data-id="${CSS.escape(id)}"]`).forEach(e => e.classList.add("sel"));
  const links = linkedIds(id);
  for (const t of links) {
    q(`[data-id="${CSS.escape(t)}"]`).forEach(e => {
      e.classList.add("lnk");
      // Replay the flash on every selection: an animation restarts only if the
      // class is removed, the style recomputed, and the class re-added. Reading
      // offsetWidth is what forces that recompute -- without it the browser
      // coalesces both class changes into one frame and nothing animates.
      e.classList.remove("flash");
      void e.offsetWidth;
      e.classList.add("flash");
    });
  }
}

// Open the editor on `id`, selecting it first so the highlight and the form
// always agree about what is being edited.
function openEditor(id) {
  select(id);
  const a = view(id);   // prefills fill the form; ANN alone decides the badge
  mountEditor(id);
  document.body.classList.add("editing");
  F.id.textContent = id;
  paintFnPanel(id);
  // Assign via .value only — annotation text is user-controlled and must
  // never be interpolated into markup. Guarded by test_editor_static.py.
  F.text.value = a.human_edited_content ?? "";
  F.text.placeholder = ocrTextOf(id);
  F.type.value = a.unit_type ?? "";
  F.lang.value = a.language ?? "";
  F.script.value = a.script ?? "";
  F.skip.checked = !!a.skip;
  F.flagged.checked = !!a.flagged;
  F.notes.value = a.notes ?? "";
  paintInfIcons(id);
}

const editing = () => document.body.classList.contains("editing");

// Park the single #editor node in the grid column of the page holding `id`, so
// it takes over that page's OCR track and leaves the scan beside it. One node
// moved rather than one editor per page: the form is reached by element id
// everywhere, so its position in the DOM is free to change.
function mountEditor(id) {
  const cols = document.querySelector(`.blk[data-id="${CSS.escape(id)}"]`)
    ?.closest(".cols");
  if (!cols) return;
  const ed = document.getElementById("editor");
  q(".cols.editing, .pg.editing").forEach(c => c.classList.remove("editing"));
  if (ed.parentElement !== cols) cols.appendChild(ed);
  cols.classList.add("editing");
  // Marks the one page that stays visible; every other .pg is hidden while
  // editing, so the document cannot scroll away from the editor.
  cols.closest(".pg")?.classList.add("editing");
}

// Leaving the editor keeps the selection: "back to blocks" means back to the
// block you were editing, still highlighted, not into an unmarked pane. It is
// also what lets Enter reopen on the same block.
//
// Only this page was in the document while editing, so the browser clamped the
// scroll offset to that short document; restoring the other pages first is what
// gives the block a real position to be measured and scrolled against. Order
// matters -- measuring before the restore reads a collapsed layout.
// `keepScroll` is for callers that are themselves navigating somewhere: two
// competing smooth scrolls in one frame is a race, and the caller's target is
// the one the user asked for.
function closeEditor(keepScroll) {
  q(".lnk").forEach(e => e.classList.remove("lnk", "flash"));
  q(".cols.editing, .pg.editing").forEach(c => c.classList.remove("editing"));
  document.body.classList.remove("editing");
  if (!SEL || keepScroll) return;
  const el = document.querySelector(`.blk[data-id="${CSS.escape(SEL)}"]`);
  // Overlap, not containment: inView() demands the whole element fit, and the
  // tallest blocks here are ~912px against a 900px viewport, so it is false for
  // them however well placed they are -- which would scroll on every close.
  if (el && !onScreen(el)) el.scrollIntoView({ behavior: "smooth", block: "center" });
}

function ocrTextOf(id) {
  const el = document.querySelector(`.blk[data-id="${CSS.escape(id)}"] .bd-ocr, .blk[data-id="${CSS.escape(id)}"] .bd`);
  return el ? el.dataset.ocr ?? el.textContent : "";
}

async function saveField(patch) {
  if (!SEL) return;
  const id = SEL;
  ANN[id] = { ...(ANN[id] || {}), ...patch };
  paintBlock(id);
  paintRail();   // an edit changes the page's `ann` count
  TOTALS = computeTotals(); paintScore(TOTALS);   // and the book-wide `edited` count
  const r = await fetch(`/api/books/${SLUG}/blocks/${encodeURIComponent(id)}`, {
    method: "PUT",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(patch),
  });
  if (r.ok) {
    // The server strips values that merely echo the prefill, so its response
    // -- not the optimistic merge above -- is the truth about what was stored.
    // An emptied record comes back {} and must clear the entry, not keep a husk.
    const saved = await r.json();
    if (Object.keys(saved).length) ANN[id] = saved; else delete ANN[id];
    toast("saved"); paintBlock(id); paintRail();
    TOTALS = computeTotals(); paintScore(TOTALS);
    if (id === SEL) paintInfIcons(id);   // server response is the truth
  } else toast("save failed");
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

// The work queue: every block needing attention, in reading order, across the
// whole book. Every page is already in the one scroll, so this is a filter over
// what is rendered -- no fetch, no page load.
//
// Rubber-stamped pages are excluded: a stamp means "I looked, it is fine
// whatever the counters say", so honouring it here is what lets the queue
// actually drain to zero instead of parking forever on blocks you have judged.
function workIds() {
  return orderedIds().filter(id => {
    const b = SCORES[id];
    return b && needsWork(b) && !isReviewed(b.page);
  });
}

// Step the work queue. Distinct from move(): j/k walks all 261 blocks, n/N walks
// only the ~43 that need you. Wraps rather than stopping at the end -- the queue
// shrinks as you work, so a hard stop at the last item would strand you one
// block short of the ones you skipped past earlier.
function moveWork(delta) {
  const ids = workIds();
  if (!ids.length) return toast("nothing needs attention");
  const at = SEL ? ids.indexOf(SEL) : -1;
  // Not in the queue (or nothing selected): go to the next one after the
  // current scroll position, so `n` means "next problem from here", not
  // "problem #1" every time you have been reading normally.
  let next;
  if (at === -1) {
    const all = orderedIds();
    const from = SEL ? all.indexOf(SEL) : -1;
    next = ids.find(id => all.indexOf(id) > from) ?? ids[0];
  } else {
    next = ids[(at + delta + ids.length) % ids.length];
  }
  select(next);
  const el = document.querySelector(`.blk[data-id="${CSS.escape(next)}"]`);
  el?.scrollIntoView({ behavior: "smooth", block: "center" });
  const i = ids.indexOf(next);
  toast(`${i + 1} / ${ids.length} needing attention`);
}

function typing(e) {
  const t = e.target;
  return t && (t.tagName === "TEXTAREA" || t.tagName === "INPUT"
    || t.tagName === "SELECT" || t.isContentEditable);
}

function wireEditor() {
  ["id", "text", "type", "lang", "script", "skip", "flagged", "notes", "fn", "fnWrap"].forEach(k => {
    F[k] = document.getElementById("ed" + k[0].toUpperCase() + k.slice(1));
  });
  // Wrapped, not passed by reference: the click event would arrive as
  // `keepScroll` and suppress the scroll-back on the two buttons that need it.
  document.getElementById("edClose").onclick = () => closeEditor();
  document.getElementById("edBack").onclick = () => closeEditor();
  document.getElementById("edLinkAdd")
    .addEventListener("click", () => addLinkRow(null));

  // One PUT carries the whole `confirmed` list, so confirming three fields on
  // a block costs one round trip rather than three.
  INF_BTN.forEach(([field, id]) => {
    document.getElementById(id).addEventListener("click", () => {
      if (!SEL) return;
      const has = confirmedOf(SEL).includes(field);
      const next = has ? confirmedOf(SEL).filter(f => f !== field)
                       : [...confirmedOf(SEL), field];
      saveField({ confirmed: next });
      paintInfIcons(SEL);
    });
  });

  // Autosave: text/notes on blur (not every keystroke), selects on change.
  F.text.addEventListener("blur", () => saveField({ human_edited_content: F.text.value || null }));
  F.notes.addEventListener("blur", () => saveField({ notes: F.notes.value }));
  F.type.addEventListener("change", () => saveField({ unit_type: F.type.value || null }));
  F.lang.addEventListener("change", () => saveField({ language: F.lang.value || null }));
  F.script.addEventListener("change", () => saveField({ script: F.script.value || null }));
  F.skip.addEventListener("change", () => saveField({ skip: F.skip.checked }));
  F.flagged.addEventListener("change", () =>
    saveField({ flagged: F.flagged.checked || null }));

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
    // n/N step only the blocks needing attention. Capital N for back, matching
    // less/vim, and deliberately not shift-j: j/k and n/N are two different
    // cursors, not two speeds of one.
    else if (e.key === "n") { e.preventDefault(); moveWork(1); }
    else if (e.key === "N") { e.preventDefault(); moveWork(-1); }
    // Enter opens the editor on the selection; once open it jumps to the text
    // area, which is where it used to go directly.
    else if (e.key === "Enter" && SEL) {
      e.preventDefault();
      if (editing()) F.text.focus(); else openEditor(SEL);
    }
    // s and 1-5 write through the form fields, so they need the editor open --
    // otherwise they would save whatever the form last held, not the selection.
    else if (e.key === "s" && SEL && editing()) {
      e.preventDefault();
      F.skip.checked = !F.skip.checked;
      saveField({ skip: F.skip.checked });
    }
    else if (/^[1-5]$/.test(e.key) && SEL && editing()) {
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
    setWorkClass(el, s);
    const conf = el.querySelector(".conf");
    if (!conf) return;
    conf.classList.toggle("bad", low);
    const minBad = s.confidence_min != null && s.confidence_min < LOWCONF_MIN;
    let badge = conf.querySelector(".cmin");
    if (minBad && !badge) {
      badge = document.createElement("span");
      badge.className = "cmin";
      badge.title = "worst token in this block";
      // Built with DOM calls, not innerHTML: the score is user-facing data and
      // this file's XSS guard (test_editor_static.py) forbids the shortcut.
      badge.append(" ", Object.assign(document.createElement("span"),
                                      { className: "ico i-arrow-down" }),
                   s.confidence_min.toFixed(2));
      conf.appendChild(badge);
    } else if (!minBad && badge) badge.remove();
  });
  q(".bx").forEach(el => {
    const s = SCORES[el.dataset.id];
    if (!s) return;
    el.classList.toggle("lowconf", isLow(s));
    setWorkClass(el, s);
  });
  applyDim();
  paintRail();   // repaints the book counter too
}

// "dim clean" in one place, for both panes. It dims by needsWork(), not by the
// confidence flag alone: dimming a block that has a dangling footnote is exactly
// the bug this fixes -- the control promises "clean" and must mean it.
function applyDim() {
  const on = document.getElementById("tgLowconf").checked;
  const stale = el => {
    const s = SCORES[el.dataset.id];
    return on && !(s && needsWork(s));
  };
  q(".blk").forEach(el => el.classList.toggle("dim", stale(el)));
  q(".bx").forEach(el => el.classList.toggle("dim", stale(el)));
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

// Floors at 120px rather than 0: below that the page tiles and filter chips
// stop being legible, and collapsing is the toggle's job, not the drag's. So a
// drag can never strand the grip somewhere it cannot be grabbed back from.
function setRail(px) {
  px = Math.min(innerWidth * 0.4, Math.max(120, Math.round(px)));
  R.setProperty("--railw", px + "px");
  localStorage.railw = px;
}

// Collapsing writes the flag but leaves localStorage.railw alone, so showing
// again returns the width you dragged to rather than resetting to the default.
function setRailHidden(hide) {
  document.body.classList.toggle("railhid", hide);
  R.setProperty("--railw", hide ? "0px" : (localStorage.railw || 280) + "px");
  const b = document.getElementById("railTog");
  b.textContent = hide ? "»" : "«";
  b.setAttribute("aria-expanded", String(!hide));
  b.title = hide ? "show the page rail" : "hide the page rail";
  if (hide) localStorage.railhid = "1"; else delete localStorage.railhid;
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

  // Width before hidden-state: setRailHidden(false) reads localStorage.railw to
  // decide what to reopen to, so restoring the flag first would reopen at the
  // default and quietly drop the remembered drag.
  if (localStorage.railw) setRail(+localStorage.railw);
  const rg = document.createElement("div");
  rg.className = "grip railgrip";
  rg.title = "drag to resize the page rail";
  document.body.appendChild(rg);
  drag(rg, ev => setRail(ev.clientX));
  const rt = document.getElementById("railTog");
  rt.onclick = () => setRailHidden(!document.body.classList.contains("railhid"));
  setRailHidden(localStorage.railhid === "1");

  // Every page renders its own grip; each one resizes the shared column split,
  // measured against its own .cols row so the maths is local to the drag.
  q(".grip[data-grip='scan']").forEach(g => drag(g, ev => {
    const row = g.parentElement.getBoundingClientRect();
    setScan((ev.clientX - row.left) / row.width);
  }));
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
  // The only way into the editor from the page. stopPropagation so the
  // enclosing .blk does not also run its select-and-scroll handler.
  q("[data-edit]").forEach(el => el.addEventListener("click", e => {
    e.stopPropagation();
    openEditor(el.dataset.edit);
  }));
  wireFnLinks(document);
  q(".bid").forEach(el => el.addEventListener("click", e => {
    e.stopPropagation();
    navigator.clipboard?.writeText(el.textContent.trim())
      .then(() => toast("copied " + el.textContent.trim()));
  }));
  wireThresholds();
  wireScore();
  wireMenu();
  document.getElementById("tgBoxes").onchange = e =>
    q(".overlay").forEach(o => o.classList.toggle("hide", !e.target.checked));
  document.getElementById("tgLabels").onchange = e =>
    q(".overlay").forEach(o => o.classList.toggle("labels", e.target.checked));
  document.getElementById("tgLowconf").onchange = () => applyDim();
}

// ── page rail ───────────────────────────────────────────────────────────────
// A worklist, not a thumbnail strip: at 90px every Devanagari page is the same
// grey rectangle, and what you navigate by (confidence, footnote breaks, how far
// you got) is not in the pixels. Everything here is derived from SCORES/ANN,
// which main() already loaded -- so no endpoint, no thumbnail pass, no cache.
let RAIL_N = 0;
let RAIL_GO = null;      // wireNav's jump, borrowed rather than reimplemented

// Page-level "I looked at this and it is fine". Not derivable: a page read
// carefully and found clean is indistinguishable from one never opened -- both
// have zero annotations. So it is a stored human judgment, keyed `page:N` in the
// same flat annotations.json (block ids are `<book>-p<n>-<seq>`, never `page:`).
function reviewKey(p) { return "page:" + p; }
function isReviewed(p) { return !!(ANN[reviewKey(p)] || {}).reviewed; }

function pageStats() {
  const m = new Map();
  for (const b of Object.values(SCORES)) {
    const s = m.get(b.page)
      || { total: 0, low: 0, ann: 0, fn: 0, fnOrphan: 0, fnUncited: 0 };
    const f = fnCounts(b);
    s.total++;
    if (isLow(b)) s.low++;
    if (annotated(ANN[b.id])) s.ann++;
    if (f.orphan || f.uncited) s.fn++;
    s.fnOrphan += f.orphan;
    s.fnUncited += f.uncited;
    m.set(b.page, s);
  }
  return m;
}

// Attention is machine-found problems only; `ann` is the opposite signal and
// must never feed it, or fixing a page would make it look worse.
//
// This is needsWork() aggregated: pageStats counts `low` from isLow() and `fn`
// from fnCounts(), the same two signals, so a page needs attention exactly when
// it holds a block that does. Change one, change the other.
function needsAttn(s) { return s.low > 0 || s.fn > 0; }

// Which kind dominates a page's rail row, so the row's edge can carry problem
// kind while you scroll 868 of them. Mirrors workKind()'s vocabulary.
function pageKind(s) {
  return s.low && s.fn ? "both" : s.low ? "low" : s.fn ? "fn" : "";
}

function pageState(p, s) {
  if (needsAttn(s) && !isReviewed(p)) return "attn";
  if (isReviewed(p)) return "rev";
  return s.ann > 0 ? "prog" : "none";
}

// A counter is a jump target, not just a number: `kind` names which block set it
// stands for, and railJump() resolves it to the first matching block on click.
// The glyph carries the meaning so the number needs no legend -- ◉ confidence,
// ※ footnote break, ✎ edited.
// Inline SVG rather than glyphs: emoji render differently per platform and sit
// off the baseline, and these have to line up in a 3-across row at 13px.
// currentColor throughout, so one CSS rule colours icon and number together.
const RAIL_ICONS = {
  // pencil — blocks you have edited
  ann: `<path d="M2 12l1-3 7-7 2 2-7 7-3 1z"/><path d="M9 3l2 2"/>`,
  // thumbs-down — blocks the OCR is unsure of
  low: `<path d="M5 2v7l3 4 1-1-1-3h4a1 1 0 001-1L14 3a1 1 0 00-1-1H5z"/><path d="M2 2h3v7H2z"/>`,
  // rubber stamp — you verified this page, whatever its counters say. Drawn on
  // a 24-box (the others are 16), so it carries its own viewBox at the call.
  stamp: `<path d="M9 3.5a3 3 0 016 0c0 2-1.6 2.6-1.6 4.2 0 .8.4 1.3.4 1.8h-3.6c0-.5.4-1 .4-1.8C10.6 6.1 9 5.5 9 3.5z"/><rect x="4.5" y="11.5" width="15" height="4.5" rx="1.6"/><path d="M4.5 19.5h15"/>`,
  // broken link — a footnote marker and its note that never met
  fn: `<path d="M6 4L4.5 2.5a2.5 2.5 0 00-3.5 3.5L2.5 7.5"/><path d="M10 12l1.5 1.5a2.5 2.5 0 003.5-3.5L13.5 8.5"/><path d="M3 13L13 3"/>`,
};

const RAIL_KINDS = [
  ["low", "low-confidence block"],
  ["fn", "footnote break"],
];

function railRow(p, s, cur) {
  // The orphan/uncited split lives in the tooltip: one chip covers both, since
  // they are two halves of one broken link and get fixed in the same visit.
  const plural = (n, word) => n + " " + word + (n === 1 ? "" : "s");
  const fnTip = [s.fnOrphan ? plural(s.fnOrphan, "orphan marker") : "",
    s.fnUncited ? plural(s.fnUncited, "uncited note") : ""].filter(Boolean).join(" · ");
  const icon = k =>
    `<svg class='ric' viewBox='0 0 16 16' aria-hidden='true'>${RAIL_ICONS[k]}</svg>`;
  // Problems only. Zero is rendered as nothing, not as "0": an empty second row
  // is the fastest possible read of "this page is fine".
  const probs = RAIL_KINDS.map(([k, label]) => {
    if (!s[k]) return "";
    const tip = (k === "fn" ? fnTip : plural(s[k], label)) + " — click to jump";
    return `<button class='rc ${k}' data-pg='${p}' data-kind='${k}'
      title='${esc(tip)}'>${icon(k)}<span class='rcn'>${s[k]}</span></button>`;
  }).join("");
  // Progress carries its denominator: "7 / 24 blocks" answers how much is left,
  // which a bare 7 cannot.
  const prog = `<button class='rc ann${s.ann ? "" : " zero"}' data-pg='${p}' data-kind='ann'
    title='${esc(s.ann + " of " + s.total + " blocks edited — click to jump")}'>${icon("ann")}<span
    class='rcn'>${s.ann}</span><span class='rof'>/ ${s.total}</span></button>`;
  const rev = isReviewed(p);
  // Problem kind on the row itself, so scrolling a long rail shows *what* is
  // wrong, not just that something is. Suppressed once stamped reviewed.
  const kind = rev ? "" : pageKind(s);
  return `<div class='rr ${pageState(p, s)}${kind ? " k-" + kind : ""}${cur ? " cur" : ""}' data-pg='${p}'>
    <span class='rn'>${p}</span>
    <div class='rst'>
      <div class='rline'>${prog}</div>
      <div class='rline rprob'>${probs}</div>
    </div>
    <button class='rv${rev ? " on" : ""}' data-pg='${p}' aria-pressed='${rev}'
      title='${rev ? "you verified this page — click to undo"
        : "stamp this page verified, whatever its counters say"}'>
      <svg class='ric' viewBox='0 0 24 24' aria-hidden='true'>${RAIL_ICONS.stamp}</svg></button>
  </div>`;
}

// Jump to the first block on page `p` matching `kind`. Deliberately always the
// first and never a cycling cursor: j/k already walks blocks, and a click that
// lands somewhere different each time is worse than one that is predictable.
// Shared by railJump() and goToIssue(): select the block and scroll it into
// view, or report why not (not rendered yet -- every page is in one scroll,
// so this should only fail if the id is stale).
function jumpToBlock(id) {
  const el = document.querySelector(`.blk[data-id="${CSS.escape(id)}"]`);
  if (!el) return toast("not rendered");
  // Same reason as go(): a block on any other page has no box while the editor
  // is open, so scrolling to it would strand you on the edited page.
  if (editing() && !el.closest(".pg")?.classList.contains("editing")) closeEditor(true);
  select(id);
  el.scrollIntoView({ behavior: "smooth", block: "center" });
}

function railJump(p, kind) {
  const hit = Object.values(SCORES)
    .filter(b => b.page === p)
    .sort((a, b) => a.reading_order - b.reading_order)
    .find(b => kind === "low" ? isLow(b)
      : kind === "ann" ? annotated(ANN[b.id])
        : (f => f.orphan || f.uncited)(fnCounts(b)));
  if (!hit) return toast("nothing to jump to");
  jumpToBlock(hit.id);
}

// An issue row's own block, not the page's first match -- railJump() always
// resolves to the first hit on a page, which is exactly the page-at-a-time
// revisit issue rows exist to skip. `unreviewed` rows carry no block (the
// problem is the page itself), so they fall back to a page jump.
function goToIssue(id, page) {
  if (!id) { RAIL_GO(page); return; }
  RAIL_GO(page);
  jumpToBlock(id);
}

// One row per issue, not per page: a page with four orphaned footnotes is
// four rows here, each carrying its own block id, so a visit resolves it
// instead of leaving the page to revisit. Built entirely from SCORES/ANN --
// the same data main() already loaded -- reusing isLow/fnCounts/annotated so
// this can never disagree with the badges or the unfiltered rail rows.
//
// `unreviewed` has no single block to blame -- the problem is the page, not
// a block on it -- so its rows carry `id: null` and a click jumps to the page
// instead of selecting a block.
function issueRows(kind) {
  const blocks = Object.values(SCORES)
    .sort((a, b) => a.page - b.page || a.reading_order - b.reading_order);
  const rows = [];
  const push = (b, detail) => rows.push({
    id: b.id, page: b.page, detail,
    preview: (b.ocr_content || "").slice(0, 80),
  });
  if (kind === "low") {
    for (const b of blocks) if (isLow(b)) push(b, "low confidence");
  } else if (kind === "fn") {
    for (const b of blocks) {
      const f = fnCounts(b);
      if (f.orphan) push(b, `${f.orphan} marker(s) with no note`);
      if (f.uncited) push(b, "note nothing cites");
    }
  } else if (kind === "edited") {
    for (const b of blocks) if (annotated(ANN[b.id])) push(b, "edited");
  } else if (kind === "unreviewed") {
    for (let p = 1; p <= RAIL_N; p++) {
      if (!isReviewed(p)) rows.push({ id: null, page: p, detail: "not yet reviewed", preview: "" });
    }
  }
  return rows;
}

// data-id lets a click resolve straight to its own block -- railJump() only
// ever resolves to the *first* match on a page, which is exactly the
// page-at-a-time revisit this replaces.
function paintIssueRows(rows) {
  document.getElementById("railRows").innerHTML = rows.length
    ? rows.map(r =>
      `<button class="ir" data-id="${esc(r.id ?? "")}" data-pg="${r.page}"
         title="${esc(r.detail)}">
         <span class="irp">p${r.page}</span>
         <span class="ird">${esc(r.detail)}</span>
         <span class="irt">${esc(r.preview)}</span>
       </button>`).join("")
    : `<div class='rempty'>nothing here</div>`;
}

// Two working modes sharing one surface: unfiltered is today's page-by-page
// sweep (one row per page, all its counters); a scoreboard kind selected is
// one row per issue of that kind. Both read the same SCORES/ANN.
function paintRail() {
  if (SCORE_FILTER) { paintIssueRows(issueRows(SCORE_FILTER)); return; }
  const stats = pageStats();
  const cur = +document.getElementById("navPage").value;
  let out = "", shown = 0;
  for (let p = 1; p <= RAIL_N; p++) {
    const s = stats.get(p)
      || { total: 0, low: 0, ann: 0, fn: 0, fnOrphan: 0, fnUncited: 0 };
    out += railRow(p, s, p === cur);
    shown++;
  }
  if (!shown) out = `<div class='rempty'>no pages match</div>`;
  // ponytail: full rebuild, ~868 trivial rows and only on edit/filter/threshold
  // -- never on the scroll path. Patch counters in place if it ever stutters.
  document.getElementById("railRows").innerHTML = out;
}

async function saveReviewed(p, on) {
  const key = reviewKey(p);
  ANN[key] = { ...(ANN[key] || {}), reviewed: on };
  paintRail();
  TOTALS = computeTotals(); paintScore(TOTALS);   // a stamp changes `unreviewed`
  const r = await fetch(`/api/books/${SLUG}/blocks/${encodeURIComponent(key)}`, {
    method: "PUT",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ reviewed: on }),
  });
  if (r.ok) {
    ANN[key] = await r.json(); paintRail();
    TOTALS = computeTotals(); paintScore(TOTALS);
  } else toast("save failed");
}

function buildRail(n, go) {
  RAIL_N = n;
  RAIL_GO = go;
  // Delegated, so a full rebuild can never drop a handler.
  document.getElementById("rail").onclick = e => {
    const box = e.target.closest(".rv");
    if (box) {
      const pg = +box.dataset.pg;
      saveReviewed(pg, !isReviewed(pg));
      return;
    }
    // Before the row handler (there is none for .ir, but the discipline is the
    // same reason .rc precedes .rr below): resolve straight to the row's own
    // block rather than falling through to a page-level jump.
    const issue = e.target.closest(".ir");
    if (issue) { goToIssue(issue.dataset.id || null, +issue.dataset.pg); return; }
    // Before the row handler: a counter sits inside .rr, and falling through
    // would scroll to the page top instead of the block you aimed at.
    const cnt = e.target.closest(".rc");
    if (cnt) { railJump(+cnt.dataset.pg, cnt.dataset.kind); return; }
    const row = e.target.closest(".rr");
    if (row) RAIL_GO(+row.dataset.pg);
  };
  paintRail();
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
    // Class move only -- this runs per animation frame, so a rail rebuild here
    // would drop frames on a real book. `nearest` is a no-op when the row is
    // already visible, so it never fights your own scrolling of the rail.
    q(".rr.cur").forEach(e => e.classList.remove("cur"));
    const r = document.querySelector(`.rr[data-pg="${p}"]`);
    if (r) { r.classList.add("cur"); r.scrollIntoView({ block: "nearest" }); }
  };
  const go = p => {
    p = Math.min(n, Math.max(1, p | 0));
    // Every page but the edited one is display:none while the editor is open,
    // so navigating to another page would scroll to something with no box and
    // silently strand you. Leaving the editor first is what the navigation
    // means anyway. Single choke point: the rail rows, prev/next and the page
    // box all route through here.
    const target = document.getElementById("pg" + p);
    if (editing() && target && !target.classList.contains("editing")) closeEditor(true);
    target?.scrollIntoView({ behavior: "smooth" });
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
      // A hidden page is a zero-height box at the origin, so `top <= 47` holds
      // for every one of them and the loop's last match wins: while editing,
      // where all pages but one are display:none, any scroll reported the last
      // page in the book. Skip what is not rendered.
      if (r.height === 0) continue;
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
  return { go, sync };
}

// Which book to open: ?book=<slug> if it names a usable one, else the first.
// Falling back rather than erroring keeps a stale bookmark from leaving SLUG
// null, which would send every autosave to /api/books/null/.
function pickBook(books) {
  const want = new URLSearchParams(location.search).get("book");
  const usable = books.filter(b => !b.problem);
  return usable.find(b => b.slug === want) || usable[0] || books[0];
}

// Rebuild by navigating, not by resetting state in place: ANN, PRE, LOWCONF,
// the rail and the panes are all built once at boot, and a swap that forgot
// one would show the previous book's annotations against this book's pages.
function wirePicker(books, current) {
  const sel = document.getElementById("bookPick");
  sel.innerHTML = books.map(b => {
    const label = b.problem ? `${b.title} — ${b.problem}` : b.title;
    return `<option value="${esc(b.slug)}"${b.problem ? " disabled" : ""}` +
           `${b.slug === current.slug ? " selected" : ""}>${esc(label)}</option>`;
  }).join("");
  sel.onchange = () => {
    const u = new URL(location.href);
    u.searchParams.set("book", sel.value);
    location.href = u.toString();
  };
  document.getElementById("bookTitle").textContent = current.title;
}

async function main() {
  const app = document.getElementById("app");
  const books = await (await fetch("/api/books")).json();
  if (!books.length) { app.textContent = "No books in manifest."; return; }
  const book = pickBook(books);
  wirePicker(books, book);
  if (book.problem) {
    app.textContent = `Cannot open ${book.title}: ${book.problem}`;
    return;
  }
  const slug = SLUG = book.slug;
  document.getElementById("bookView").href = `/preview/${slug}/`;
  const imp = await (await fetch(`/api/books/${slug}/import`, { method: "POST" })).json();
  const n = imp.pages;
  Object.assign(ANN,
    await (await fetch(`/api/books/${slug}/annotations`)).json());

  document.getElementById("legend").innerHTML = Object.entries(TYPE_COLORS)
    .map(([t, c]) => `<span class='lg'><i style='background:${c}'></i>${t}</span>`).join("");

  const sections = [];
  for (let p = 1; p <= n; p++) {
    const data = await (await fetch(`/api/books/${slug}/pages/${p}`)).json();
    // Adopt the manifest's cutoffs before rendering, since pageSection() flags
    // blocks as it builds them.
    if (data.lowconf_avg != null) LOWCONF = data.lowconf_avg;
    if (data.lowconf_min != null) LOWCONF_MIN = data.lowconf_min;
    // The page payload's `annotation` is prefill-merged, so it feeds PRE only.
    // ANN is loaded separately from stored records, or the rail would count
    // every `references` block and running head as an edit nobody made.
    data.blocks.forEach(b => { if (b.annotation) PRE[b.id] = b.annotation; });
    sections.push(pageSection(data));
  }
  app.innerHTML = sections.join("");
  wire();
  wirePanes();
  const nav = wireNav(n);
  wireEditor();
  orderedIds().forEach(paintBlock);
  buildRail(n, nav.go);
  // Same client-side computation as every later repaint, so load and post-edit
  // states can never disagree -- there is only the one way to get these numbers.
  TOTALS = computeTotals();
  paintScore(TOTALS);
}

main();
