"""Opmaak in de stijl van WisconStart: donker navy, kaarten met dunne randen, groen/zilver accent, ronde avatars."""
import html
from pathlib import Path
from urllib.parse import quote

from . import config

e = html.escape
BG, CARD, CARD2, LINE = "#0b1120", "#111a2e", "#16213a", "#24304a"
TEXT, MUTED = "#e6eaf2", "#8a96ad"
GREEN, RED, PURPLE, AMBER, BLUE = "#22c55e", "#f87171", "#94a3b8", "#fbbf24", "#86efac"
ASSETS = Path(__file__).resolve().parent / "assets"

PERSON_SVG = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
              f"<circle cx='32' cy='32' r='32' fill='{CARD2}'/>"
              f"<circle cx='32' cy='32' r='29.5' fill='none' stroke='#3b4a68' stroke-width='2'/>"
              f"<circle cx='32' cy='24' r='9' fill='#5b6b8a'/>"
              f"<path d='M16 47c0-9 7.2-15 16-15s16 6 16 15z' fill='#5b6b8a'/></svg>")
PERSON = "data:image/svg+xml;utf8," + quote(PERSON_SVG)

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root {{ --bg:{BG}; --card:{CARD}; --card2:{CARD2}; --line:{LINE}; --text:{TEXT}; --muted:{MUTED};
        --green:{GREEN}; --red:{RED}; --purple:{PURPLE}; --amber:{AMBER}; --blue:{BLUE}; }}
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp h1, .stApp h2,
.stApp h3, .stApp h4, .stApp button p, .stApp [data-testid="stMarkdownContainer"] {{
  font-family: 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif; }}
.stApp {{ background: radial-gradient(1200px 600px at 10% -10%, #14213a 0%, transparent 60%),
                      radial-gradient(900px 500px at 110% 0%, #0f2420 0%, transparent 55%), var(--bg); }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stHeader"], [data-testid="stHeader"] div {{ pointer-events: none; }}
[data-testid="stHeader"] button, [data-testid="stHeader"] a, [data-testid="stHeader"] [role="button"] {{ pointer-events: auto; }}
[data-testid="stSidebar"] {{ background: #0d1527; border-right: 1px solid var(--line); }}
.block-container {{ padding-top: 2.2rem; max-width: 1640px; padding-left: 3rem; padding-right: 3rem; }}
@media (max-width: 640px) {{ .block-container {{ padding-left: 1rem; padding-right: 1rem; }} }}
h1, h2, h3 {{ letter-spacing: -.02em; }}
[data-testid="stExpander"] details {{ background: var(--card); border: 1px solid var(--line); border-radius: 14px; }}
[data-testid="stDataFrame"] {{ border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }}
.stTabs [role="tablist"] {{ gap: 8px; flex-wrap: wrap; border-bottom: 0; box-shadow: none; }}
.stTabs [data-testid="stTab"] {{ background: var(--card); border: 1px solid var(--line); border-radius: 999px;
  padding: 6px 14px; height: auto; margin: 0; }}
.stTabs [data-testid="stTab"] p {{ font-size: 13px; font-weight: 600; }}
.stTabs [data-testid="stTab"][aria-selected="true"] {{ background: #0f2a1c; border-color: var(--green); }}
[data-testid="stForm"] {{ background: var(--card); border: 1px solid var(--line); border-radius: 18px; }}
.st-key-navmenu {{ gap: 2px !important; }}
.st-key-navmenu button {{ justify-content: flex-start !important; text-align: left !important; width: 100% !important;
  border-radius: 10px !important; padding: 9px 14px !important; min-height: 0 !important; border: 0 !important;
  background: transparent !important; color: #cbd5e1 !important; font-weight: 600 !important;
  border-left: 3px solid transparent !important; }}
.st-key-navmenu button p {{ font-size: 15px !important; text-align: left !important; }}
.st-key-navmenu button:hover {{ background: rgba(148,163,184,.10) !important; color: #f1f5f9 !important; }}
.st-key-navmenu button[kind="primary"], .st-key-navmenu button[data-testid="stBaseButton-primary"] {{
  background: rgba(34,197,94,.14) !important; color: #f1f5f9 !important; border-left: 3px solid #22c55e !important; }}
.st-key-navmenu button > div {{ justify-content: flex-start !important; width: 100%; }}

.st-key-darkhorses [data-baseweb="select"] > div {{ min-height: 50px; font-size: 15px; font-weight: 600; }}
.wd-dh {{ display: flex; gap: 14px; align-items: center; background: var(--card); border: 1px solid var(--line);
  border-radius: 16px; padding: 12px 14px; margin: 8px 0 14px; min-height: 92px; box-sizing: border-box; }}
.wd-dh .n {{ font-size: 16px; font-weight: 800; color: var(--text); }}
.wd-dh .s {{ font-size: 12.5px; color: var(--muted); margin-top: 3px; }}
.wd-dh .ws-av {{ box-shadow: 0 0 0 2.5px var(--amber); border-radius: 50%; flex: 0 0 auto; }}
.wd-dh.empty {{ border-style: dashed; background: transparent; }}
.wd-dh-ph {{ width: 64px; height: 64px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
  font-size: 28px; background: var(--card2); flex: 0 0 auto; }}
.wd-dh.out {{ opacity: .6; }} .wd-dh.out .ws-av {{ box-shadow: 0 0 0 2.5px #475569; filter: grayscale(1); }}
.ws-hero {{ background: linear-gradient(135deg, #162033 0%, #121a2a 55%, #0f2622 100%); border: 1px solid #2a3a4f;
  border-radius: 20px; padding: 22px 26px; margin-bottom: 16px; display: flex; justify-content: space-between;
  align-items: center; gap: 16px; box-shadow: 0 10px 40px rgba(0,0,0,.35); }}
.ws-kicker {{ font-size: 12px; font-weight: 800; letter-spacing: .16em; color: var(--blue); text-transform: uppercase; }}
.ws-title {{ font-size: 30px; font-weight: 800; color: var(--text); line-height: 1.15; margin-top: 4px; }}
.ws-sub {{ font-size: 13px; color: var(--muted); margin-top: 4px; }}
.ws-pill {{ display: inline-block; font-size: 11px; font-weight: 700; line-height: 1; padding: 5px 9px;
  border-radius: 999px; white-space: nowrap; vertical-align: middle; }}
.ws-kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px; }}
.ws-kpi {{ background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px; }}
.ws-kpi .v {{ font-size: 28px; font-weight: 800; line-height: 1.1; }}
.ws-kpi .l {{ font-size: 11px; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: var(--muted); margin-top: 2px; }}
.ws-kpi .s {{ font-size: 11px; color: var(--muted); margin-top: 2px; }}
.ws-card {{ background: var(--card); border: 1px solid var(--line); border-radius: 18px; padding: 16px 18px;
  box-shadow: 0 6px 24px rgba(0,0,0,.25); margin-bottom: 14px; }}
.ws-card h4 {{ margin: 0 0 6px; font-size: 17px; font-weight: 800; color: var(--text); }}
.ws-label {{ font-size: 11px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }}
.ws-muted {{ color: var(--muted); font-size: 12.5px; }}
.ws-av {{ position: relative; border-radius: 50%; flex: 0 0 auto; background: var(--card2); box-shadow: 0 0 0 2px #24304a; overflow: hidden; }}
.ws-av img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center top; border-radius: 50%; }}
.ws-warn {{ border-left: 4px solid var(--amber); background: rgba(251,191,36,.08); border-radius: 12px; padding: 10px 14px;
  margin: 6px 0 12px; font-size: 13.5px; }}
.ws-ok {{ border-left: 4px solid var(--green); background: rgba(34,197,94,.08); border-radius: 12px; padding: 10px 14px;
  margin: 6px 0 12px; font-size: 13.5px; }}
.wd-tbl {{ width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13.5px; }}
.wd-tbl th {{ font-size: 10.5px; font-weight: 800; letter-spacing: .07em; text-transform: uppercase; color: var(--muted);
  text-align: right; padding: 8px 8px; border-bottom: 1px solid var(--line); white-space: nowrap; }}
.wd-tbl td {{ padding: 9px 8px; border-bottom: 1px solid rgba(148,163,184,.10); text-align: right; white-space: nowrap; }}
.wd-tbl th:nth-child(-n+2), .wd-tbl td:nth-child(-n+2) {{ text-align: left; }}
.wd-tbl td.tot {{ font-size: 17px; font-weight: 800; }}
.wd-tbl tr.me td {{ background: rgba(34,197,94,.08); }}
.wd-scroll-x {{ overflow-x: auto; }}
.wd-line {{ display: grid; grid-template-columns: 1fr auto 1fr; gap: 10px; align-items: center; padding: 8px 10px;
  border-radius: 12px; background: var(--card2); margin-bottom: 6px; border-left: 4px solid #3b4a68; font-size: 13.5px; }}
.wd-line.ok {{ border-left-color: var(--green); background: rgba(34,197,94,.10); }}
.wd-line.bad {{ border-left-color: var(--red); background: rgba(248,113,113,.10); }}
.wd-line .who {{ display: flex; align-items: center; gap: 8px; min-width: 0; }}
.wd-line .who span {{ overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.wd-line .r {{ justify-content: flex-end; text-align: right; }}
.wd-line s {{ color: var(--muted); }}
.wd-day {{ font-size: 15px; font-weight: 800; margin: 16px 0 2px; color: var(--text); }}
.wd-day:first-child {{ margin-top: 2px; }}
.wd-sess {{ font-size: 10.5px; font-weight: 800; letter-spacing: .07em; text-transform: uppercase; color: var(--muted);
           margin: 6px 0 6px; }}
.wd-foot {{ margin-top: 28px; padding-top: 14px; border-top: 1px solid var(--line); display: flex; align-items: center;
  gap: 10px; color: var(--muted); font-size: 12px; }}
@media (max-width: 640px) {{ .ws-title {{ font-size: 23px; }} .ws-hero {{ flex-direction: column; align-items: flex-start; padding: 18px; }}
  .ws-kpi {{ padding: 10px 11px; }} .ws-kpi .v {{ font-size: 21px; }} .ws-kpi .l {{ font-size: 9.5px; }} }}
</style>
"""


def css():
    return CSS


def _svg_img(name, width, height, alt):
    svg = " ".join((ASSETS / name).read_text(encoding="utf-8").split())
    return f'<img src="data:image/svg+xml;utf8,{quote(svg)}" width="{width}" height="{height}" alt="{alt}">'


def logo(size=60):
    """Klein logo: alleen het rondje met de bracket (voor hero's, kaarten en het tabblad)."""
    return _svg_img("logo_icon.svg", size, size, config.GAME_NAME)


def logo_full(width=260):
    """Volledig logo: bracket in de cirkel, de finalelijn draagt het woordmerk."""
    return _svg_img("logo_full.svg", width, round(width * 112 / 404), config.GAME_NAME)


def brand():
    return f"<div style='margin:0 0 14px -4px;'>{logo_full(250)}</div>"


def hero(kicker, title, sub, right=""):
    return (f"<div class='ws-hero'><div style='display:flex;gap:16px;align-items:center;'>{logo(64)}<div>"
            f"<div class='ws-kicker'>{kicker}</div><div class='ws-title'>{title}</div>"
            f"<div class='ws-sub'>{sub}</div></div></div><div>{right}</div></div>")


def kpis(items):
    """items: [(waarde, label, kleur[, sub])]"""
    out = []
    for it in items:
        v, l, c = it[:3]
        sub = f"<div class='s'>{e(it[3])}</div>" if len(it) > 3 and it[3] else ""
        out.append(f"<div class='ws-kpi'><div class='v' style='color:{c};'>{v}</div><div class='l'>{e(l)}</div>{sub}</div>")
    return "<div class='ws-kpis'>" + "".join(out) + "</div>"


def pill(text, bg, fg="#ffffff", size=11):
    return f"<span class='ws-pill' style='background:{bg};color:{fg};font-size:{size}px;'>{text}</span>"


def initials(name):
    """'Lihao Wen' -> 'LW': eerste letter van de voornaam en van het laatste woord."""
    w = [x for x in (name or "").replace("-", " ").split() if x[:1].isalpha()]
    return ((w[0][0] + (w[-1][0] if len(w) > 1 else "")) if w else "?").upper()


def initials_img(name):
    """Rond plaatje met initialen (data-URI), voor spelers zonder foto. Zelfde stijl als in het bracket."""
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><circle cx='32' cy='32' r='32' fill='#0f2a1c'/>"
           f"<text x='32' y='33' text-anchor='middle' dominant-baseline='central' font-family='Segoe UI,Helvetica,Arial,sans-serif' "
           f"font-size='25' font-weight='800' fill='{BLUE}' letter-spacing='.5'>{e(initials(name))}</text></svg>")
    return "data:image/svg+xml;utf8," + quote(svg)


def avatar(url=None, size=32, name=""):
    """Foto als die er is (zonder poppetje erachter); anders een rondje met initialen."""
    src = e(url) if url else initials_img(name)
    return (f"<div class='ws-av' style='width:{size}px;height:{size}px;'>"
            f"<img src=\"{src}\" alt=\"\" loading=\"lazy\"></div>")


def footer():
    gaming = (ASSETS / "wisconsan_gaming.svg")
    mark = _svg_img("wisconsan_gaming.svg", 150, 58, "WisconSan Gaming") if gaming.exists() else "<b>WisconSan Gaming</b>"
    return f"<div class='wd-foot'><span>part of</span>{mark}</div>"


def welcome_hero(sub):
    """Kop van de welkomstpagina: het volledige logo groot, met de uitleg eronder."""
    return (f"<div class='ws-hero' style='flex-direction:column;align-items:flex-start;gap:8px;'>{logo_full(440)}"
            f"<div class='ws-sub' style='font-size:14px;margin-left:4px;'>{sub}</div></div>")
