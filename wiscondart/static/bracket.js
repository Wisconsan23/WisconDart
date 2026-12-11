// WisconDart bracket-component (st.components.v2). Alles gebeurt in de browser: een klik zet de winnaar direct
// door naar de volgende ronde; Python krijgt de picks pas na een korte pauze (debounced autosave).
const SIZES = [64, 32, 16, 8, 4, 2, 1], OFF = [0, 64, 96, 112, 120, 124, 126];
const RN = ["Ronde 1", "Ronde 2", "Ronde 3", "Ronde 4", "Kwartfinale", "Halve finale", "Finale"];
const PTS_DEFAULT = [10, 20, 40, 80, 160, 320, 640];
const VIEWS = ["Kwart 1", "Kwart 2", "Kwart 3", "Kwart 4", "Finaleweek"];
const SAVE_MS = 700;
// Geen foto: rond plaatje met initialen ("Lihao Wen" -> "LW"), zelfde stijl als in de rest van de app.
const initials = (n) => {
  const w = String(n || "").replace(/-/g, " ").split(/\s+/).filter((x) => /^\p{L}/u.test(x));
  return w.length ? (w[0][0] + (w.length > 1 ? w[w.length - 1][0] : "")).toUpperCase() : "?";
};
const initialsImg = (n) => "data:image/svg+xml;utf8," + encodeURIComponent(
  "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><circle cx='32' cy='32' r='32' fill='#0f2a1c'/>" +
  "<text x='32' y='33' text-anchor='middle' dominant-baseline='central' font-family='Segoe UI,Helvetica,Arial,sans-serif' " +
  "font-size='25' font-weight='800' fill='#86efac' letter-spacing='.5'>" + esc(initials(n)) + "</text></svg>");

const roundOf = (m) => { for (let r = 6; r >= 0; r--) if (m >= OFF[r]) return r; };
const parentOf = (m) => { const r = roundOf(m); return r === 6 ? null : OFF[r + 1] + ((m - OFF[r]) >> 1); };
const kidsOf = (m) => { const r = roundOf(m), i = m - OFF[r]; return r === 0 ? null : [OFF[r - 1] + 2 * i, OFF[r - 1] + 2 * i + 1]; };
const entrants = (m, p) => { const k = kidsOf(m); return k ? [p[k[0]], p[k[1]]] : [2 * m, 2 * m + 1]; };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function viewMatches(v) {
  const out = [];
  if (v < 4) for (let r = 0; r < 5; r++) { const n = SIZES[r] / 4; const ms = []; for (let i = n * v; i < n * (v + 1); i++) ms.push(OFF[r] + i); out.push([r, ms]); }
  else for (let r = 4; r < 7; r++) { const ms = []; for (let i = 0; i < SIZES[r]; i++) ms.push(OFF[r] + i); out.push([r, ms]); }
  return out;
}
const viewCount = (v) => v < 4 ? 31 : 7;
function viewDone(v, p) { let n = 0; for (const [, ms] of viewMatches(v)) for (const m of ms) if (p[m] != null) n++; return n; }

// slot -> ronde waarin hij verloor
function eliminatedSet(res) {
  const out = new Map();
  for (const k of Object.keys(res)) {
    const m = +k, w = res[k];
    const [a, b] = entrants(m, res);
    for (const s of [a, b]) if (s != null && s !== w) out.set(s, roundOf(m));
  }
  return out;
}

export default function (component) {
  const { parentElement: root, data, setStateValue, setTriggerValue } = component;
  let st = root.__wd;
  if (!st || st.rev !== data.rev) {
    const old = st;
    st = root.__wd = { rev: data.rev, picks: (data.picks || []).slice(0, 127), view: old ? old.view : 0, timer: null, sent: 0 };
    while (st.picks.length < 127) st.picks.push(null);
    if (old && old.timer) clearTimeout(old.timer);
  }
  st.data = data; st.set = setStateValue; st.trig = setTriggerValue;
  st.root = root;
  if (!root.__wdMounted) mount(root);
  render(root, st);
  return () => { flush(st); };
}

function flush(st) {
  if (st.timer) { clearTimeout(st.timer); st.timer = null; send(st); }
}
function send(st) {
  st.sent = Date.now();
  st.set("picks", { picks: st.picks.slice(), t: st.sent });
  status(st);
}
function schedule(st) {
  if (st.timer) clearTimeout(st.timer);
  st.pending = true;
  status(st);
  st.timer = setTimeout(() => { st.timer = null; st.pending = false; send(st); }, SAVE_MS);
}
function status(st) {
  const el = st.root && st.root.querySelector(".wd-save");
  if (!el) return;
  const saved = (st.data.saved_t || 0) >= st.sent && !st.timer;
  if (st.data.locked) { el.textContent = ""; return; }
  el.className = "wd-save " + (saved ? "ok" : "busy");
  el.textContent = saved ? (st.sent ? "✓ Opgeslagen" : "Automatisch opslaan aan") : "Opslaan…";
}

function mount(root) {
  root.__wdMounted = true;
  const wrap = document.createElement("div");
  wrap.className = "wd";
  wrap.innerHTML = `<div class="wd-top"><div class="wd-seg"></div><div class="wd-prog"><span class="wd-count"></span><span class="wd-save"></span></div></div>
    <div class="wd-scroll"><div class="wd-board"></div></div>`;
  root.appendChild(wrap);
  wrap.addEventListener("click", (e) => {
    const st = root.__wd;   // altijd de actuele staat (na een reset is dit een nieuw object)
    const seg = e.target.closest("[data-view]");
    if (seg) { st.view = +seg.dataset.view; render(root, st, true); return; }
    const info = e.target.closest("[data-info]");
    if (info) { e.stopPropagation(); st.trig("info", { slot: +info.dataset.info, t: Date.now() }); return; }
    const row = e.target.closest("[data-pick]");
    if (!row || st.data.locked) return;
    const m = +row.dataset.m, s = +row.dataset.pick;
    pick(st, m, s);
    render(root, st);
    schedule(st);
  });
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden" && root.__wd) flush(root.__wd); });
}

function pick(st, m, s) {
  const p = st.picks, old = p[m];
  if (old === s) return;
  p[m] = s;
  // afhankelijke latere keuzes met de afgevallen (oude) winnaar leegmaken
  let c = m;
  while (old != null && (c = parentOf(c)) != null && p[c] === old) p[c] = null;
}

function render(root, st, resetScroll) {
  const d = st.data, p = st.picks;
  const pl = d.players, jokers = new Set(d.jokers || []), res = d.results || {};
  const out = eliminatedSet(res);
  const pts = d.points || PTS_DEFAULT;
  const total = p.filter((x) => x != null).length;
  root.querySelector(".wd-count").innerHTML = `<b>${total}</b> / 127 partijen ingevuld`;
  root.querySelector(".wd-seg").innerHTML = VIEWS.map((n, v) => {
    const done = viewDone(v, p), all = viewCount(v);
    return `<button data-view="${v}" class="${v === st.view ? "on" : ""}">${n}<span class="${done === all ? "full" : ""}">${done}/${all}</span></button>`;
  }).join("");
  const sc = root.querySelector(".wd-scroll");
  const left = sc.scrollLeft;
  const cols = viewMatches(st.view);
  const unit = st.view < 4 ? 16 : 4;   // aantal partijen in de eerste kolom
  const board = root.querySelector(".wd-board");
  board.className = "wd-board" + (d.locked ? " locked" : "") + (st.view === 4 ? " fw" : "");
  board.style.setProperty("--rows", unit);
  board.innerHTML = cols.map(([r, ms]) => `<div class="wd-col">
      <div class="wd-rh">${RN[r]}<small>${pts[r]} ptn</small></div>
      <div class="wd-ms">${ms.map((m) => match(m, r, p, pl, jokers, res, out, d.joker_name || "Joker")).join("")}</div></div>`).join("")
    + (st.view === 4 ? champion(p, pl) : "");
  sc.scrollLeft = resetScroll ? 0 : left;
  board.querySelectorAll("img").forEach((img) => { img.onerror = () => { img.onerror = null; img.src = initialsImg(img.dataset.n); }; });
  status(st);
}

function champion(p, pl) {
  const c = p[126];
  const who = c != null ? pl[c] : null;
  return `<div class="wd-col wd-champ"><div class="wd-rh">Wereldkampioen</div><div class="wd-ms"><div class="wd-cbox">
    ${who ? `<img src="${esc(who.img || initialsImg(who.n))}" data-n="${esc(who.n)}" alt=""><div class="n">${esc(who.n)}</div>` : `<div class="wd-trophy">🏆</div><div class="n muted">Kies de winnaar van de finale</div>`}
  </div></div></div>`;
}

function match(m, r, p, pl, jokers, res, out, jname) {
  const [a, b] = entrants(m, p);
  const w = p[m], actual = res[m];
  const row = (s, k) => {
    if (s == null) return `<div class="wd-p empty"><span class="av"></span><span class="nm">Winnaar ${r === 0 ? "" : "vorige partij"}</span></div>`;
    const x = pl[s];
    let cls = "wd-p";
    if (w != null) cls += w === s ? " win" : " lose";
    if (actual != null && w === s) cls += actual === s ? " ok" : " bad";
    // uitgeschakeld: vanaf de ronde waarin hij verloor doorstrepen (eerdere, gewonnen rondes blijven groen);
    // lichtrood waar jij hem hebt laten winnen of laten doorgaan
    if (out.has(s) && out.get(s) <= r) cls += " out" + ((w === s || r > 0) && !cls.includes(" bad") ? " bad" : "");
    const seed = x.seed ? `<span class="sd">${x.seed}</span>` : "";
    const jk = jokers.has(s) ? `<span class="jk" title="${esc(jname)}">★</span>` : "";
    return `<div class="${cls}" data-pick="${s}" data-m="${m}" title="${esc(x.n)} wint deze partij">
      <img class="av" src="${esc(x.img || initialsImg(x.n))}" data-n="${esc(x.n)}" alt="" loading="lazy">${seed}<span class="nm">${esc(x.n)}</span>${jk}
      <button class="in" data-info="${s}" title="Spelerinfo" aria-label="Spelerinfo ${esc(x.n)}">i</button></div>`;
  };
  return `<div class="wd-m${w != null ? " done" : ""}">${row(a, 0)}${row(b, 1)}</div>`;
}
