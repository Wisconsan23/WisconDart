"""WisconDart — bracket-voorspelspel voor het PDC WK darts 2026/27.
Lokaal: streamlit run streamlit_app.py   (zonder Supabase-secrets draait een demomodus zonder opslag)
Online: Streamlit Community Cloud, main file streamlit_app.py, secrets SUPABASE_URL en SUPABASE_ANON_KEY.
"""
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

from wiscondart import bracket as bk, config, db, ui, wiki
from wiscondart import component

# Streamlit Cloud laadt na een update soms alleen dit bestand opnieuw en houdt oude versies van de
# hulpmodules in het geheugen. ui is puur (alleen functies en tekst), dus altijd vers inladen is veilig.
import importlib  # noqa: E402
ui = importlib.reload(ui)

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title=config.GAME_NAME, layout="wide",
                   page_icon=str(ROOT / "wiscondart" / "assets" / "logo_icon.svg"))
st.html(ui.css())
NL = ZoneInfo("Europe/Amsterdam")
DEMO = not db.configured()
e = ui.e
P = bk.players()
SEEDED = {p["slot"] for p in P if p["seed"]}


def now():
    return datetime.now(timezone.utc)


def deadline_passed():
    if DEMO and st.session_state.get("demo_after"):
        return True
    return now() >= config.DEADLINE


def fmt_dl():
    d = config.DEADLINE.astimezone(NL)
    days = ["ma", "di", "wo", "do", "vr", "za", "zo"]
    return f"{days[d.weekday()]} {d:%d-%m %H:%M}"


def countdown():
    s = int((config.DEADLINE - now()).total_seconds())
    if s <= 0:
        return "Deadline verstreken"
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m = s // 60
    return (f"{d}d " if d else "") + f"{h}u {m:02d}m"


# ------------------------------------------------------------------ data (Supabase of demo)

@st.cache_data(ttl=45, show_spinner=False)
def _results_cached(_bust=0):
    rows = db.results()
    return ({int(r["match_no"]): int(r["winner_slot"]) for r in rows},
            {int(r["match_no"]): (r.get("score") or "") for r in rows})


@st.cache_data(ttl=90, show_spinner=False)
def _wiki():
    """Uitslagen en schema rechtstreeks van Wikipedia (zelfde bron als de GitHub-ophaler, maar zonder op die
    te wachten). Lukt het ophalen niet, dan leeg: dan tellen alleen de uitslagen in de database."""
    try:
        text = wiki.fetch(timeout=12)
        return wiki.results(text, P), wiki.schedule(text, P)
    except Exception:
        return {}, {}


def match_schedule():
    """{partij: {"start": datetime UTC, "order": n}}; alleen partijen die al met namen in het schema staan."""
    return _wiki()[1]


def results():
    if DEMO:
        return st.session_state.setdefault("demo_results", {}), st.session_state.setdefault("demo_scores", {})
    res, scores = _results_cached(st.session_state.get("res_bust", 0))
    live = _wiki()[0]
    if live:   # database (en handmatige admin-uitslagen) gaat voor; Wikipedia vult aan wat er nog niet in staat
        res, scores = dict(res), dict(scores)
        for m, (w, sc) in live.items():
            if m not in res:
                res[m], scores[m] = w, sc
        res = {m: w for m, w in res.items() if _reachable(m, res)}
    return res, scores


def _reachable(m, res):
    """Een uitslag telt alleen als de winnaar volgens eerdere uitslagen echt in die partij stond."""
    a, c = bk.actual_entrants(m, res)
    return res[m] in (a, c)


@st.cache_data(ttl=60, show_spinner=False)
def _submitted_cached(_bust=0):
    return [b for b in db.all_brackets() if b["status"] == "submitted"]


def submitted_brackets():
    if DEMO:
        b = st.session_state.get("bk")
        return [{**b, "user_id": "demo", "profiles": {"display_name": "Demo"}}] if b and b["status"] == "submitted" else []
    return _submitted_cached()


def load_my_bracket():
    if DEMO:
        row = None
    else:
        row = db.my_bracket()
    row = row or {"picks": [], "jokers": [], "status": "draft"}
    st.session_state["bk"] = {"picks": bk.normalize(row.get("picks")), "jokers": bk.valid_jokers(row.get("jokers")),
                              "status": row.get("status", "draft"), "saved_t": 0}
    st.session_state["rev"] = st.session_state.get("rev", 0) + 1


def save(**fields):
    if DEMO:
        return True
    try:
        db.save_bracket(**fields)
        return True
    except db.DBError as ex:
        st.session_state["save_error"] = str(ex)
        return False


# ------------------------------------------------------------------ auth

def auth_page():
    st.markdown(ui.welcome_hero(f"PDC WK darts 2026/27 · Alexandra Palace · voorspel het hele schema, van 128 spelers "
                                f"tot de wereldkampioen. Deadline {fmt_dl()}."), unsafe_allow_html=True)
    c1, c2 = st.columns([1, 1.3], gap="large")
    with c1:
        t_in, t_up = st.tabs(["Inloggen", "Account maken"])
        with t_in:
            with st.form("login"):
                em = st.text_input("E-mailadres", autocomplete="email")
                pw = st.text_input("Wachtwoord", type="password", autocomplete="current-password")
                if st.form_submit_button("Inloggen", type="primary", use_container_width=True):
                    try:
                        db.sign_in(em.strip(), pw)
                        st.session_state["forget"] = False
                        st.rerun()
                    except db.DBError as ex:
                        st.error(str(ex))
        with t_up:
            with st.form("signup"):
                nm = st.text_input("Naam (zichtbaar in de stand)", max_chars=30)
                em2 = st.text_input("E-mailadres", key="su_em", autocomplete="email")
                pw2 = st.text_input("Wachtwoord (min. 6 tekens)", type="password", key="su_pw", autocomplete="new-password")
                code = join_code()
                jc = st.text_input("Deelnamecode", key="su_code", help="Krijg je van de organisator.") if code else ""
                if st.form_submit_button("Account maken", type="primary", use_container_width=True):
                    if code and jc.strip().casefold() != code.casefold():
                        st.error("Onjuiste deelnamecode. Vraag de code aan de organisator.")
                    elif not nm.strip():
                        st.error("Vul een naam in.")
                    else:
                        try:
                            if db.sign_up(em2.strip(), pw2, nm.strip()):
                                st.session_state["forget"] = False
                                st.rerun()
                            st.success("Account gemaakt. Bevestig je e-mailadres via de link in je mail en log daarna in.")
                        except db.DBError as ex:
                            st.error(str(ex))
    with c2:
        st.markdown(rules_html(), unsafe_allow_html=True)


def join_code():
    """Deelnamecode uit de secrets (JOIN_CODE). Niet ingesteld = iedereen met de link kan een account maken."""
    try:
        return str(st.secrets.get("JOIN_CODE", "")).strip()
    except Exception:
        return ""


def rules_html():
    pts = "".join(f"<tr><td>{n}</td><td></td><td>{p}</td></tr>" for n, p in zip(config.ROUND_NAMES, config.ROUND_POINTS))
    return (f"<div class='ws-card'><h4>Zo werkt het</h4><div class='ws-muted' style='font-size:13.5px;line-height:1.55;'>"
            f"Vul vóór de eerste partij ({fmt_dl()}) alle 127 partijen in: klik op de speler die volgens jou wint, hij schuift "
            f"meteen door naar de volgende ronde. Kies daarnaast {config.N_JOKERS} <b>{e(config.JOKER_NAME_PLURAL)}</b>: "
            f"ongeplaatste spelers die je per gewonnen partij <b>+{config.JOKER_BONUS}</b> extra opleveren, in elke ronde. "
            f"Alles wordt automatisch opgeslagen; alleen <b>ingediende</b> brackets doen mee. Andermans brackets zie je pas na de deadline."
            f"</div><table class='wd-tbl' style='margin-top:10px;'><tr><th>Ronde</th><th></th><th>Punten per juiste winnaar</th></tr>{pts}"
            f"<tr><td>{e(config.JOKER_NAME)}</td><td></td><td>+{config.JOKER_BONUS} per gewonnen partij</td></tr></table></div>")


# ------------------------------------------------------------------ mijn bracket

def on_picks():
    v = st.session_state.get("bracket_cmp")
    val = (v.get("picks") if hasattr(v, "get") else getattr(v, "picks", None)) if v is not None else None
    if not val:
        return
    b = st.session_state["bk"]
    if b["status"] == "submitted" or deadline_passed():
        return
    picks = bk.normalize(val.get("picks"))
    if picks != b["picks"] and save(picks=picks, status="draft"):
        b["picks"] = picks
    b["saved_t"] = val.get("t", 0)


def on_info():
    v = st.session_state.get("bracket_cmp")
    val = (v.get("info") if hasattr(v, "get") else getattr(v, "info", None)) if v is not None else None
    if val:
        st.session_state["show_player"] = val.get("slot")


def on_joker(i):
    b = st.session_state["bk"]
    j = list(b["jokers"]) + [None] * config.N_JOKERS
    j = j[:config.N_JOKERS]
    j[i] = st.session_state.get(f"joker_{i}")
    new = [x for x in j if x is not None]
    if len(set(new)) < len(new):
        st.session_state["save_error"] = f"Je kunt dezelfde speler niet twee keer als {config.JOKER_NAME} kiezen."
        st.session_state[f"joker_{i}"] = None
        return
    if save(jokers=new, status="draft"):
        b["jokers"] = new


@st.dialog("Spelerinfo", width="large")
def player_dialog(slot):
    p = P[slot]
    info = bk.players_info().get(p["id"]) or {}
    seed = f"Seed {p['seed']}" if p["seed"] else ("Internationale qualifier" if p["qualifier"] else "Ongeplaatst")
    left = ui.avatar(info.get("photo"), 150, p["name"])
    has_page = bool(info.get("url"))
    rank = f"#{info['ranking']}" if info.get("ranking") else ("Niet op de ranglijst" if info.get("unranked") else None)
    if has_page:
        rows = [("Walk-on", info.get("walk_on")), ("Wereldranglijst", rank), ("Bijnaam", info.get("nickname"))]
    else:   # geen PDC-profielpagina: alleen wat we wel weten (ranglijst), verder niets invullen
        rows = [("Wereldranglijst", rank)] if rank else []
    titles = info.get("titles") or []
    hl = info.get("highlights") or []
    body = "".join(f"<div style='margin-bottom:8px;'><div class='ws-label'>{k}</div><div style='font-size:15px;font-weight:600;'>"
                   f"{e(str(v)) if v else '<span class=ws-muted>–</span>'}</div></div>" for k, v in rows)
    body += "" if not has_page else ("<div class='ws-label' style='margin-top:6px;'>Titels</div>" +
             ("<div style='font-size:13.5px;line-height:1.5;'>" + "<br>".join(e(t) for t in titles) + "</div>" if titles
              else "<div class='ws-muted'>–</div>"))
    body += "" if not (has_page or hl) else ("<div class='ws-label' style='margin-top:10px;'>Opvallend in 2026</div>" +
             ("<div style='font-size:13.5px;line-height:1.5;'>" + "<br>".join(e(t) for t in hl[:3]) + "</div>" if hl
              else "<div class='ws-muted'>–</div>"))
    st.html(f"<div style='display:flex;gap:22px;align-items:flex-start;flex-wrap:wrap;'>{left}<div style='flex:1;min-width:220px;'>"
            f"<div style='font-size:24px;font-weight:800;'>{e(p['name'])}</div>"
            f"<div style='margin:4px 0 12px;'>{ui.pill(seed, '#14532d', ui.GREEN)}</div>{body}</div></div>")
    if has_page:
        st.caption(f"Bron: [PDC-spelerspagina]({info['url']}); opvallend dit jaar: Wikipedia (2026-seizoen)")
    elif rows or hl:
        st.caption("Geen PDC-spelerspagina. Bron: Wikipedia (PDC-ranglijst en 2026-seizoen)")
    cr = info.get("photo_credit")
    if cr:
        st.caption(f"Foto: {cr['artist']} · [{cr['license']}, Wikimedia Commons]({cr['page']})")


def dark_horse_card(slot, res, out):
    """Kaartje onder een Dark Horse-keuze: foto, naam, ranglijst en (tijdens het toernooi) de verdiende bonus."""
    if slot is None:
        return (f"<div class='wd-dh empty'><div class='wd-dh-ph'>🐎</div><div><div class='n'>Nog geen "
                f"{e(config.JOKER_NAME)}</div><div class='s'>Kies een ongeplaatste speler</div></div></div>")
    p = P[slot]
    info = bk.players_info().get(p["id"]) or {}
    rank = (f"Wereldranglijst #{info['ranking']}" if info.get("ranking")
            else "Niet op de ranglijst" if info.get("unranked") else ("Internationale qualifier" if p["qualifier"] else ""))
    wins = sum(1 for w in res.values() if w == slot)
    if wins or slot in out:
        state = (f"<span style='color:{ui.GREEN};font-weight:800;'>+{wins * config.JOKER_BONUS} ptn</span> · "
                 + ("uitgeschakeld" if slot in out else "nog in de race"))
    else:
        state = e(rank)
    return (f"<div class='wd-dh{' out' if slot in out else ''}'>{ui.avatar(info.get('photo'), 64, p['name'])}<div>"
            f"<div class='n'>{e(p['name'])}</div><div class='s'>{state}</div></div></div>")


def page_bracket():
    if "bk" not in st.session_state:
        load_my_bracket()
    b = st.session_state["bk"]
    res, _ = results()
    locked = b["status"] == "submitted" or deadline_passed()
    miss = bk.missing(b["picks"], b["jokers"])
    n = sum(x is not None for x in b["picks"])
    status = "Ingediend" if b["status"] == "submitted" else "Niet ingediend"
    st.markdown(ui.hero("PDC WK darts 2026/27 · Alexandra Palace", "Mijn bracket",
                        f"Deadline {fmt_dl()} · nog {countdown()}" if not deadline_passed() else "De deadline is verstreken: je bracket staat vast.",
                        ui.pill(status, ui.GREEN if status == "Ingediend" else "#334155", "#052e16" if status == "Ingediend" else ui.TEXT, 13)),
                unsafe_allow_html=True)
    st.markdown(ui.kpis([(f"{n}<span style='font-size:16px;color:{ui.MUTED}'> / 127</span>", "Partijen ingevuld", ui.BLUE),
                         (f"{len(b['jokers'])} / {config.N_JOKERS}", config.JOKER_NAME_PLURAL, ui.AMBER),
                         (status, "Status", ui.GREEN if status == "Ingediend" else ui.TEXT),
                         (countdown() if not deadline_passed() else "Dicht", "Tot de deadline", ui.PURPLE)]),
                unsafe_allow_html=True)
    if err := st.session_state.pop("save_error", None):
        st.error(f"Opslaan mislukt: {err}")

    # Jokers
    st.markdown(f"<div class='ws-label' style='margin:4px 0 6px;'>★ Jouw {e(config.JOKER_NAME_PLURAL)} · +{config.JOKER_BONUS} "
                f"per gewonnen partij · geen geplaatste spelers</div>", unsafe_allow_html=True)
    opts = sorted((p["slot"] for p in P if p["slot"] not in SEEDED), key=lambda s: P[s]["name"])
    with st.container(key="darkhorses"):
        jc = st.columns(config.N_JOKERS, gap="medium")
    out = bk.eliminated(res)
    for i in range(config.N_JOKERS):
        cur = b["jokers"][i] if i < len(b["jokers"]) else None
        if st.session_state.get(f"joker_{i}", "x") != cur:
            st.session_state[f"joker_{i}"] = cur
        jc[i].selectbox(f"{config.JOKER_NAME} {i + 1}", [None] + opts, key=f"joker_{i}", on_change=on_joker, args=(i,),
                        format_func=lambda s: "Kies een speler…" if s is None else P[s]["name"],
                        disabled=locked, label_visibility="collapsed", placeholder="Kies een speler…")
        jc[i].html(dark_horse_card(cur, res, out))

    component.render(key="bracket_cmp", picks=b["picks"], jokers=b["jokers"], locked=locked,
                     rev=f"{st.session_state.get('rev', 0)}:{b['status']}", saved_t=b["saved_t"], results=res,
                     on_picks=on_picks, on_info=on_info)
    if (slot := st.session_state.pop("show_player", None)) is not None:
        player_dialog(slot)

    # Indienen / bewerken
    if deadline_passed():
        msg = ("Je bracket is ingediend en doet mee." if b["status"] == "submitted"
               else "Je bracket is niet ingediend vóór de deadline en doet niet mee.")
        st.markdown(f"<div class='{'ws-ok' if b['status'] == 'submitted' else 'ws-warn'}'>{msg}</div>", unsafe_allow_html=True)
    elif b["status"] == "submitted":
        c1, c2 = st.columns([3, 1])
        c1.markdown("<div class='ws-ok'>✓ <b>Ingediend.</b> Je bracket doet mee. Wil je nog iets veranderen? Klik op Bewerken; "
                    "daarna moet je opnieuw indienen.</div>", unsafe_allow_html=True)
        if c2.button("Bewerken", use_container_width=True):
            if save(status="draft", submitted_at=None):
                b["status"] = "draft"
                st.rerun()
    else:
        c1, c2 = st.columns([3, 1])
        if miss:
            parts = ", ".join(f"<b>{k}</b>: {v}" for k, v in miss.items())
            c1.markdown(f"<div class='ws-warn'>Nog niet compleet. Ontbreekt: {parts}. Alles wordt automatisch opgeslagen; "
                        f"indienen kan zodra alles is ingevuld.</div>", unsafe_allow_html=True)
        else:
            c1.markdown("<div class='ws-ok'>Alles ingevuld. Vergeet niet in te dienen: alleen ingediende brackets doen mee.</div>",
                        unsafe_allow_html=True)
        if c2.button("Indienen", type="primary", disabled=bool(miss), use_container_width=True):
            if save(picks=b["picks"], jokers=b["jokers"], status="submitted", submitted_at=now().isoformat()):
                b["status"] = "submitted"
                st.rerun()


# ------------------------------------------------------------------ stand

DAYS_NL = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]
MONTHS_NL = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
             "november", "december"]


def by_schedule(ms, line):
    """De partijen ms in speelvolgorde, gegroepeerd per dag en sessie (tijden in NL-tijd). Partijen die nog niet
    met namen in het schema staan, komen onderaan zonder datum. line(m) geeft de html van één partij."""
    sch = match_schedule()
    known = sorted((m for m in ms if m in sch), key=lambda m: (sch[m]["start"], sch[m]["order"]))
    html, day, sess = "", None, None
    for m in known:
        t = sch[m]["start"].astimezone(NL)
        if t.date() != day:
            day, sess = t.date(), None
            html += (f"<div class='wd-day'>{DAYS_NL[t.weekday()].capitalize()} {t.day} {MONTHS_NL[t.month - 1]}</div>")
        if t != sess:
            sess = t
            html += f"<div class='wd-sess'>{'Middagsessie' if t.hour < 17 else 'Avondsessie'} · vanaf {t:%H:%M}</div>"
        html += line(m)
    rest = [m for m in ms if m not in sch]
    if rest:
        if known:
            html += "<div class='wd-day'>Datum nog niet bekend</div>"
        html += "".join(line(m) for m in rest)
    return html


def current_round(res):
    for r in range(7):
        if any(m not in res for m in range(bk.OFFSETS[r], bk.OFFSETS[r] + bk.SIZES[r])):
            return r
    return 6


@st.fragment(run_every=config.AUTOREFRESH_SECONDS)
def dh_active(r, out):
    """'2/3': hoeveel van iemands Dark Horses nog niet zijn uitgeschakeld."""
    js = bk.valid_jokers(r["b"].get("jokers") or [])
    return f"{sum(1 for j in js if j not in out)}/{config.N_JOKERS}"


def page_standings():
    res, scores = results()
    rows = []
    for b in submitted_brackets():
        s = bk.score(b["picks"], b["jokers"], res)
        rows.append({"id": b["user_id"], "name": (b.get("profiles") or {}).get("display_name") or "?", **s, "b": b})
    rows.sort(key=lambda r: (-r["total"], -r["max"], r["name"].lower()))
    played = len(res)
    st.markdown(ui.hero("Live stand", "Stand", f"Ververst automatisch elke {config.AUTOREFRESH_SECONDS // 60} minuten · "
                        f"{played} van 127 partijen gespeeld"), unsafe_allow_html=True)
    if not deadline_passed():
        st.markdown(ui.kpis([("—", "Gespeeld", ui.BLUE), (countdown(), "Tot de deadline", ui.PURPLE)]), unsafe_allow_html=True)
        st.markdown("<div class='ws-warn'>De stand en andermans brackets zijn zichtbaar vanaf de deadline.</div>", unsafe_allow_html=True)
        if not DEMO:
            try:
                ps = db.participants()
                lines = "".join(f"<tr><td>{e(p['display_name'])}</td><td>{ui.pill('Ingediend', ui.GREEN, '#052e16') if p['status'] == 'submitted' else ui.pill('Niet ingediend', '#422006', ui.AMBER)}</td></tr>"
                                for p in ps)
                st.markdown(f"<div class='ws-card'><h4>Deelnemers ({len(ps)})</h4><table class='wd-tbl'>{lines}</table></div>",
                            unsafe_allow_html=True)
            except db.DBError as ex:
                st.caption(f"Deelnemers niet geladen: {ex}")
        return
    me = (db.user() or {}).get("id") if not DEMO else "demo"
    lead = rows[0] if rows else None
    st.markdown(ui.kpis([(len(rows), "Deelnemers", ui.BLUE), (f"{played}/127", "Gespeeld", ui.TEXT),
                         (e(lead["name"]) if lead else "—", "Koploper", ui.GREEN, f"{lead['total']} ptn" if lead else ""),
                         (config.ROUND_NAMES[current_round(res)], "Huidige ronde", ui.PURPLE)]), unsafe_allow_html=True)
    if not rows:
        st.info("Nog geen ingediende brackets.")
        return
    out = bk.eliminated(res)
    head = "".join(f"<th>{h}</th>" for h in ["#", "Deelnemer", "Totaal", *config.ROUND_SHORT, "★ " + config.JOKER_NAME, "Max"])
    # een ronde krijgt een getal (ook 0) zodra er in die ronde iets is gespeeld; latere rondes blijven een puntje
    started = [any(m in res for m in range(bk.OFFSETS[k], bk.OFFSETS[k] + bk.SIZES[k])) for k in range(7)]
    body, rank, prev = "", 0, None
    for i, r in enumerate(rows):
        if r["total"] != prev:
            rank, prev = i + 1, r["total"]
        cells = "".join(f"<td>{v}</td>" if started[i] else "<td class='ws-muted'>·</td>" for i, v in enumerate(r["per_round"]))
        body += (f"<tr class='{'me' if r['id'] == me else ''}'><td>{rank}</td><td><b>{e(r['name'])}</b></td>"
                 f"<td class='tot' style='color:{ui.BLUE}'>{r['total']}</td>{cells}<td style='color:{ui.AMBER}'>{r['joker']}"
                 f"<div style='margin-top:3px;'><span title='{e(config.JOKER_NAME_PLURAL)} nog in de race' "
                 f"style='display:inline-block;background:#cbd5e1;color:#0b1120;border-radius:999px;padding:0 7px;"
                 f"font-size:10.5px;font-weight:800;white-space:nowrap;line-height:17px;'>\u265e\ufe0e {dh_active(r, out)}</span></div></td>"
                 f"<td class='ws-muted'>{r['max']}</td></tr>")
    st.markdown(f"<div class='ws-card wd-scroll-x'><table class='wd-tbl'><tr>{head}</tr>{body}</table></div>", unsafe_allow_html=True)

    st.markdown("<div class='ws-label' style='margin:10px 0 4px;'>Voorspellingen bekijken</div>", unsafe_allow_html=True)
    names = [r["name"] for r in rows]
    default = next((i for i, r in enumerate(rows) if r["id"] == me), 0)
    who = st.selectbox("Deelnemer", range(len(rows)), index=default, format_func=lambda i: f"{names[i]} · {rows[i]['total']} ptn",
                       label_visibility="collapsed", key="sel_part")
    show_predictions(rows[who], res, scores)


def show_predictions(row, res, scores):
    b = row["b"]
    picks = bk.normalize(b["picks"])
    out = bk.eliminated(res)
    key = "pred_round"
    if key not in st.session_state:
        st.session_state[key] = current_round(res)
    c1, c2, c3 = st.columns([1, 4, 1])
    def step(d):   # callback: de ronde is al aangepast voordat de knoppen (en hun 'disabled') getekend worden
        st.session_state[key] = min(6, max(0, st.session_state[key] + d))
    c1.button("◀", use_container_width=True, disabled=st.session_state[key] == 0, on_click=step, args=(-1,))
    c3.button("▶", use_container_width=True, disabled=st.session_state[key] == 6, on_click=step, args=(1,))
    r = st.session_state[key]
    c2.markdown(f"<div style='text-align:center;font-size:18px;font-weight:800;padding-top:4px;'>{config.ROUND_NAMES[r]} "
                f"<span class='ws-muted'>· {config.ROUND_POINTS[r]} ptn per juiste winnaar · {row['per_round'][r]} ptn gescoord</span></div>",
                unsafe_allow_html=True)
    info = bk.players_info()

    def line(m):
        pk = picks[m]
        w = res.get(m)
        a, c = bk.actual_entrants(m, res)
        if pk is None:
            cls, left = "", "<span class='ws-muted'>geen keuze</span>"
        else:
            nm = e(P[pk]["name"])
            if w is not None:
                cls = "ok" if w == pk else "bad"
            else:
                cls = "bad" if pk in out else ""      # jouw speler ligt er al uit: deze partij kan niet meer goed
            nm = f"<s>{nm}</s>" if pk in out and w != pk else nm   # gewonnen partijen blijven groen, niet doorgestreept
            left = f"{ui.avatar((info.get(P[pk]['id']) or {}).get('photo'), 26, P[pk]['name'])}<span><b>{nm}</b></span>"
        if w is not None:
            mid = f"<span class='ws-muted'>{e(scores.get(m, ''))}</span>"
            right = f"<span>{e(P[w]['name'])}</span>{ui.avatar((info.get(P[w]['id']) or {}).get('photo'), 26, P[w]['name'])}"
        else:
            vs = " – ".join(e(P[s]["name"]) if s is not None else "?" for s in (a, c))
            mid, right = "<span class='ws-muted'>nog te spelen</span>", f"<span class='ws-muted'>{vs}</span>"
        return f"<div class='wd-line {cls}'><div class='who'>{left}</div>{mid}<div class='who r'>{right}</div></div>"
    lines = by_schedule(range(bk.OFFSETS[r], bk.OFFSETS[r] + bk.SIZES[r]), line)
    st.markdown(f"<div class='ws-card'><div class='ws-between ws-label' style='display:flex;justify-content:space-between;"
                f"margin-bottom:8px;'><span>Voorspelling van {e(row['name'])}</span><span>Werkelijke winnaar</span></div>{lines}</div>",
                unsafe_allow_html=True)
    js = bk.valid_jokers(b["jokers"])
    jl = "".join(f"<div class='wd-line {'bad' if s in out else 'ok' if row['joker_detail'].get(s) else ''}'><div class='who'>"
                 f"{ui.avatar((info.get(P[s]['id']) or {}).get('photo'), 26, P[s]['name'])}<span><b>{'<s>' + e(P[s]['name']) + '</s>' if s in out else e(P[s]['name'])}</b></span></div>"
                 f"<span></span><div class='who r'><b style='color:{ui.AMBER}'>+{row['joker_detail'].get(s, 0)}</b></div></div>" for s in js)
    st.markdown(f"<div class='ws-card'><h4>★ {e(config.JOKER_NAME_PLURAL)} · +{row['joker']}</h4>{jl}</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ uitslagen

@st.fragment(run_every=config.AUTOREFRESH_SECONDS)
def page_results():
    res, scores = results()
    st.markdown(ui.hero("Alexandra Palace", "Uitslagen", f"{len(res)} van 127 partijen gespeeld · ververst automatisch"),
                unsafe_allow_html=True)
    r = st.segmented_control("Ronde", list(range(7)), format_func=lambda i: config.ROUND_NAMES[i],
                             default=current_round(res), key="res_round", label_visibility="collapsed")
    r = current_round(res) if r is None else r
    info = bk.players_info()

    def line(m):
        a, c = bk.actual_entrants(m, res)
        w = res.get(m)

        def side(s, right=False):
            if s is None:
                return "<span class='ws-muted'>nog niet bekend</span>"
            nm = e(P[s]["name"]) + (f" <span class='ws-muted'>({P[s]['seed']})</span>" if P[s]["seed"] else "")
            nm = f"<b>{nm}</b>" if w == s else (f"<span class='ws-muted'>{nm}</span>" if w is not None else nm)
            av = ui.avatar((info.get(P[s]["id"]) or {}).get("photo"), 26, P[s]["name"])
            return f"<span>{nm}</span>{av}" if right else f"{av}<span>{nm}</span>"
        mid = e(scores.get(m, "")) if w is not None else "<span class='ws-muted'>–</span>"
        return (f"<div class='wd-line {'ok' if w is not None else ''}'><div class='who'>{side(a)}</div>"
                f"<b>{mid}</b><div class='who r'>{side(c, True)}</div></div>")
    lines = by_schedule(range(bk.OFFSETS[r], bk.OFFSETS[r] + bk.SIZES[r]), line)
    st.markdown(f"<div class='ws-card'>{lines}</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ admin

def page_admin():
    st.markdown(ui.hero("Alleen voor de beheerder", "Admin · uitslagen", "Handmatig invoeren of corrigeren. "
                        "De automatische ophaler (GitHub Actions) overschrijft handmatige uitslagen niet."), unsafe_allow_html=True)
    if deadline_passed() and not DEMO:
        _admin_late_submit()
    res, scores = results()
    r = st.segmented_control("Ronde", list(range(7)), format_func=lambda i: config.ROUND_SHORT[i],
                             default=current_round(res), key="adm_round")
    r = current_round(res) if r is None else r
    for m in range(bk.OFFSETS[r], bk.OFFSETS[r] + bk.SIZES[r]):
        a, c = bk.actual_entrants(m, res)
        if a is None or c is None:
            continue
        cols = st.columns([3, 3, 1.4, 1.2, 1.2])
        cur = res.get(m)
        win = cols[0].radio(f"#{m}", [a, c], index=[a, c].index(cur) if cur in (a, c) else None, horizontal=True,
                            format_func=lambda s: P[s]["name"], key=f"adm_w_{m}", label_visibility="collapsed")
        cols[1].markdown(f"<span class='ws-muted'>Partij {m - bk.OFFSETS[r] + 1}: {e(P[a]['name'])} – {e(P[c]['name'])}</span>",
                         unsafe_allow_html=True)
        sc = cols[2].text_input("Score", value=scores.get(m, ""), key=f"adm_s_{m}", placeholder="3-1", label_visibility="collapsed")
        if cols[3].button("Opslaan", key=f"adm_save_{m}", disabled=win is None, use_container_width=True):
            _admin_set(m, win, sc)
        if cols[4].button("Wissen", key=f"adm_del_{m}", disabled=cur is None, use_container_width=True):
            _admin_del(m)


def _admin_late_submit():
    """Na de deadline: concepten die niet zijn ingediend, met een knop om ze alsnog te laten meedoen."""
    try:
        drafts = db.admin_drafts()
    except db.DBError as ex:
        st.caption(f"Niet-ingediende brackets niet geladen: {ex}")
        return
    if not drafts:
        return
    with st.expander(f"Niet ingediend ({len(drafts)}) · alsnog laten meedoen", expanded=True):
        st.caption("Telt het concept zoals het nu is. Lege partijen leveren 0 punten op, "
                   f"ontbrekende {config.JOKER_NAME_PLURAL} geen bonus. Voorspellingen veranderen niet.")
        for d in drafts:
            c = st.columns([3, 2, 2, 2])
            c[0].markdown(f"**{e(d['display_name'])}**")
            c[1].markdown(f"{d['filled']} / 127 partijen")
            c[2].markdown(f"{d['jokers']} / {config.N_JOKERS} {e(config.JOKER_NAME_PLURAL)}")
            if c[3].button("Toch laten meedoen", key=f"late_{d['user_id']}", use_container_width=True):
                try:
                    db.admin_submit(d["user_id"])
                    submitted_brackets.clear()
                    st.toast(f"{d['display_name']} doet mee.")
                    st.rerun()
                except db.DBError as ex:
                    st.error(str(ex))
    st.divider()


def _admin_set(m, win, sc):
    res, scores = results()
    if DEMO:
        res[m], scores[m] = win, sc
    else:
        try:
            db.set_result(m, win, sc, "admin")
        except db.DBError as ex:
            st.error(str(ex))
            return
    # latere uitslagen die niet meer kloppen (andere winnaar doorgeschoven) worden niet automatisch gewist: check zelf
    st.session_state["res_bust"] = time.time()
    st.toast(f"Opgeslagen: {P[win]['name']} wint")
    st.rerun()


def _admin_del(m):
    res, scores = results()
    if DEMO:
        res.pop(m, None)
        scores.pop(m, None)
    else:
        db.delete_result(m)
    st.session_state["res_bust"] = time.time()
    st.rerun()


# ------------------------------------------------------------------ shell

def keep_session():
    """Inlog onthouden: na verversen de bewaarde sessie herstellen, en de actuele token steeds bijwerken.
    Geeft False zolang nog niet bekend is of er een bewaarde sessie is (dan even niets tonen)."""
    if DEMO:
        return True
    logged_in = db.user() is not None
    stored = component.remember(save=db.refresh_token(), clear=st.session_state.get("forget", False),
                                want=not logged_in and not st.session_state.get("forget", False))
    if logged_in or st.session_state.get("forget"):
        return True
    if stored is None:                      # de browser heeft nog niet geantwoord
        return False
    if stored and not st.session_state.get("restore_tried") and db.restore(stored):
        st.rerun()
    st.session_state["restore_tried"] = True
    return True


def main():
    if not keep_session():
        st.markdown("<div class='ws-muted' style='padding:40px 0;text-align:center;'>Laden…</div>", unsafe_allow_html=True)
        return
    if (not DEMO and not db.user()) or (DEMO and "welkom" in st.query_params):   # ?welkom: voorbeeld in demo
        auth_page()
        st.html(ui.footer())
        return
    prof = {"display_name": "Demo", "is_admin": True} if DEMO else db.profile()
    pages = {"bracket": "🎯  Mijn bracket", "stand": "🏆  Stand", "uitslagen": "📋  Uitslagen", "info": "ℹ️  Spelregels"}
    if prof.get("is_admin"):
        pages["admin"] = "🛠️  Admin"
    page = st.session_state.setdefault("page", "bracket")
    with st.sidebar:
        st.html(ui.brand())
        with st.container(key="navmenu"):
            for k, label in pages.items():
                if st.button(label, key=f"nav_{k}", type="primary" if page == k else "secondary", use_container_width=True):
                    st.session_state["page"] = k
                    st.rerun()
        st.divider()
        st.caption(f"Ingelogd als **{prof.get('display_name')}**" + (" · demomodus (geen Supabase)" if DEMO else ""))
        if DEMO:
            st.toggle("Demo: na de deadline", key="demo_after")
        if not DEMO:
            with st.popover("🔑 Wachtwoord wijzigen", use_container_width=True):
                with st.form("pw_change", clear_on_submit=True):
                    old = st.text_input("Huidig wachtwoord", type="password", autocomplete="current-password")
                    new = st.text_input("Nieuw wachtwoord (min. 6 tekens)", type="password", autocomplete="new-password")
                    new2 = st.text_input("Nieuw wachtwoord nogmaals", type="password", autocomplete="new-password")
                    if st.form_submit_button("Opslaan", type="primary", use_container_width=True):
                        if new != new2:
                            st.error("De twee nieuwe wachtwoorden zijn niet gelijk.")
                        else:
                            try:
                                db.change_password(old, new)
                                st.success("Je wachtwoord is gewijzigd.")
                            except db.DBError as ex:
                                st.error(str(ex))
        if not DEMO and st.button("Uitloggen", use_container_width=True):
            db.sign_out()
            st.session_state["forget"] = True       # ook de bewaarde inlog in deze browser wissen
            for k in ("bk", "page"):
                st.session_state.pop(k, None)
            st.rerun()
        st.html(ui.footer())
    if page == "bracket":
        page_bracket()
    elif page == "stand":
        page_standings()
    elif page == "uitslagen":
        page_results()
    elif page == "admin" and prof.get("is_admin"):
        page_admin()
    else:
        st.markdown(ui.hero("PDC WK darts 2026/27", "Spelregels", f"Deadline {fmt_dl()}"), unsafe_allow_html=True)
        st.markdown(rules_html(), unsafe_allow_html=True)


main()
