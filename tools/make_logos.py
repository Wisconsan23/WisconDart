"""Genereert de logovarianten (SVG) in wiscondart/assets/variants/. Palet: zilver/grijs + groen (+ mint als derde)."""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "wiscondart" / "assets" / "variants"
OUT.mkdir(parents=True, exist_ok=True)

SILVER, SILVER2, SLATE, SLATE2 = "#e2e8f0", "#94a3b8", "#475569", "#334155"
GREEN, GREEN2, MINT = "#22c55e", "#15803d", "#86efac"
FONT = "Inter,Segoe UI,Helvetica,Arial,sans-serif"


def svg(w, h, body, defs=""):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink' "
            f"viewBox='0 0 {w} {h}' width='{w}' height='{h}'><defs>{defs}</defs>{body}</svg>\n")


# ---------------------------------------------------------------- WisconDart

def bracket(x, y, s=1.0, win=GREEN, lose=SLATE, sw=5.0, end=None):
    """Bracket 4 -> 2 -> 1, linksboven op (x, y), schaal s. Winnaarspad (2e speler, dan bovenste helft) in groen.
    Geeft (svg, eind-x, eind-y) van het punt waar de finalelijn begint."""
    Y = [0, 24, 50, 74]
    a, b, c = 22, 44, 44                 # x van de verbinders
    def P(px, py):
        return f"{x + px * s:.1f} {y + py * s:.1f}"
    lw = sw
    L = lambda d, col: (f"<path d='{d}' fill='none' stroke='{col}' stroke-width='{lw}' "
                        f"stroke-linecap='round' stroke-linejoin='round'/>")
    parts = [
        L(f"M{P(0, Y[1])} H{x + a * s:.1f} V{y + 12 * s:.1f}", lose),
        L(f"M{P(0, Y[2])} H{x + a * s:.1f} V{y + 62 * s:.1f} M{P(0, Y[3])} H{x + a * s:.1f} V{y + 62 * s:.1f}", lose),
        L(f"M{P(a, 62)} H{x + b * s:.1f} V{y + 37 * s:.1f}", lose),
        # winnaarspad: bovenste speler, steeds een trapje omlaag naar de finale
        L(f"M{P(0, Y[0])} H{x + a * s:.1f} V{y + 12 * s:.1f} H{x + b * s:.1f} V{y + 37 * s:.1f}", win),
    ]
    return "".join(parts), x + c * s, y + 37 * s


def wd_a():
    """A: bracket + woordmerk op de finalelijn."""
    br, ex, ey = bracket(10, 18, 1.0)
    body = (br +
            f"<path d='M{ex} {ey} H392' stroke='{GREEN}' stroke-width='5' stroke-linecap='round'/>"
            f"<circle cx='398' cy='{ey}' r='7' fill='none' stroke='{SILVER2}' stroke-width='2'/>"
            f"<circle cx='398' cy='{ey}' r='2.6' fill='{GREEN}'/>"
            f"<text x='70' y='{ey - 9}' font-family='{FONT}' font-weight='800' font-size='38' letter-spacing='-.5'>"
            f"<tspan fill='{SILVER}'>Wiscon</tspan><tspan fill='{GREEN}'>Dart</tspan></text>"
            f"<text x='71' y='{ey + 21}' font-family='{FONT}' font-weight='700' font-size='11.5' letter-spacing='3.2' "
            f"fill='{SILVER2}'>WK DARTS · BRACKET</text>")
    return svg(410, 112, body)


def dart_h(x0, x1, y, col=SILVER, groove="#0b1120"):
    """Liggende dartpijl: compacte flight bij x0, lange schacht (waar de tekst op staat), barrel + punt bij x1."""
    f_end = x0 + 20
    br_end = x1 - 16
    br_start = br_end - 62
    gr = "".join(f"<path d='M{br_start + 14 + 9 * k:.1f} {y - 4.4} v8.8' stroke='{groove}' stroke-width='1.6'/>" for k in range(5))
    return (f"<path d='M{f_end:.1f} {y - 1.2} L{x0 + 5:.1f} {y - 10} Q{x0:.1f} {y - 11} {x0 + 1:.1f} {y - 6} L{x0 + 4:.1f} {y - 1.2} Z' fill='{GREEN}'/>"
            f"<path d='M{f_end:.1f} {y + 1.2} L{x0 + 5:.1f} {y + 10} Q{x0:.1f} {y + 11} {x0 + 1:.1f} {y + 6} L{x0 + 4:.1f} {y + 1.2} Z' fill='{GREEN2}'/>"
            f"<path d='M{f_end - 4:.1f} {y} H{br_start:.1f}' stroke='{SILVER2}' stroke-width='3' stroke-linecap='round'/>"
            f"<path d='M{br_start:.1f} {y - 3} Q{br_start + 5:.1f} {y - 5} {br_start + 10:.1f} {y - 5} H{br_end - 5:.1f} "
            f"Q{br_end:.1f} {y - 5} {br_end + 2:.1f} {y - 1.6} V{y + 1.6} Q{br_end:.1f} {y + 5} {br_end - 5:.1f} {y + 5} "
            f"H{br_start + 10:.1f} Q{br_start + 5:.1f} {y + 5} {br_start:.1f} {y + 3} Z' fill='{col}'/>" + gr +
            f"<path d='M{br_end + 2:.1f} {y - 1} L{x1:.1f} {y} L{br_end + 2:.1f} {y + 1} Z' fill='{SILVER2}'/>")


def wd_b():
    """B: de finalelijn wordt een dartpijl; woordmerk erboven, tagline eronder."""
    br, ex, ey = bracket(10, 18, 1.0)
    body = (br + f"<path d='M{ex} {ey} H60' stroke='{GREEN}' stroke-width='5' stroke-linecap='round'/>" +
            dart_h(58, 404, ey) +
            f"<text x='86' y='{ey - 10}' font-family='{FONT}' font-weight='800' font-size='38' letter-spacing='-.5'>"
            f"<tspan fill='{SILVER}'>Wiscon</tspan><tspan fill='{GREEN}'>Dart</tspan></text>"
            f"<text x='87' y='{ey + 24}' font-family='{FONT}' font-weight='700' font-size='11.5' letter-spacing='3.2' "
            f"fill='{SILVER2}'>WK DARTS · BRACKET</text>")
    return svg(412, 112, body)


def wd_c():
    """C: bracket in een cirkel; de finalelijn breekt uit de cirkel en draagt het woordmerk."""
    cx, cy, r = 56, 56, 48
    br, ex, ey = bracket(cx - 32, cy - 37 * .86, .86, sw=4.4)
    body = (f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='#0f172a' stroke='{SILVER2}' stroke-width='2.5'/>"
            f"<circle cx='{cx}' cy='{cy}' r='{r - 6}' fill='none' stroke='{SLATE2}' stroke-width='1'/>" + br +
            f"<path d='M{ex:.1f} {ey:.1f} H398' stroke='{GREEN}' stroke-width='4.4' stroke-linecap='round'/>"
            f"<text x='118' y='{ey - 9:.1f}' font-family='{FONT}' font-weight='800' font-size='36' letter-spacing='-.5'>"
            f"<tspan fill='{SILVER}'>Wiscon</tspan><tspan fill='{GREEN}'>Dart</tspan></text>"
            f"<text x='119' y='{ey + 21:.1f}' font-family='{FONT}' font-weight='700' font-size='11' letter-spacing='3' "
            f"fill='{SILVER2}'>WK DARTS · BRACKET</text>")
    return svg(404, 112, body)


def wd_icon():
    """Los icoon (favicon/header): bracket in cirkel, eindigend in een bullseye."""
    cx = cy = 32
    br, ex, ey = bracket(14, cy - 37 * .5, .5, sw=3.4)   # ruim binnen de cirkel
    body = (f"<circle cx='{cx}' cy='{cy}' r='29' fill='#0f172a' stroke='{SILVER2}' stroke-width='2.5'/>" + br +
            f"<path d='M{ex:.1f} {ey:.1f} H48' stroke='{GREEN}' stroke-width='3.4' stroke-linecap='round'/>")
    return svg(64, 64, body)


# ---------------------------------------------------------------- WisconSan Gaming

def icons(col=SILVER):
    sw = 1.8
    S = f"fill='none' stroke='{col}' stroke-width='{sw}' stroke-linecap='round' stroke-linejoin='round'"
    dart = (f"<g id='i-dart' transform='rotate(-40)'>"
            f"<path d='M-4.5 -0.6 L-9.5 -6.2 Q-12.4 -6.8 -12.2 -4 L-10.2 -0.6 Z' fill='{col}'/>"
            f"<path d='M-4.5 0.6 L-9.5 6.2 Q-12.4 6.8 -12.2 4 L-10.2 0.6 Z' fill='{SILVER2}'/>"
            f"<rect x='-5.5' y='-1' width='5' height='2' rx='1' fill='{SILVER2}'/>"
            f"<path d='M-.5 -2.2 Q1 -3 2.4 -3 H6.2 Q7.6 -3 8.6 -1 V1 Q7.6 3 6.2 3 H2.4 Q1 3 -.5 2.2 Z' fill='{col}'/>"
            f"<path d='M2.2 -3 v6 M3.9 -3 v6 M5.6 -3 v6' stroke='#0b1120' stroke-width='.9'/>"
            f"<path d='M8.6 -.6 L13.5 0 L8.6 .6 Z' fill='{col}'/></g>")
    bike = (f"<g id='i-bike' {S}><circle cx='-7.5' cy='2.5' r='5'/><circle cx='7.5' cy='2.5' r='5'/>"
            f"<path d='M-7.5 2.5 L-3 -5 H4.5 L7.5 2.5 M-3 -5 L0 2.5 L4.5 -5 M0 2.5 H-7.5 M-4.5 -7.5 H-1.5 M4.5 -5 L3.6 -8 H6.4'/></g>")
    ball = (f"<g id='i-ball' {S}><circle r='8'/><path d='M-8 0 H8 M0 -8 V8'/><path d='M-5.6 -5.6 Q-1.8 0 -5.6 5.6 M5.6 -5.6 Q1.8 0 5.6 5.6'/></g>")
    foot = (f"<g id='i-foot' transform='rotate(-30)'><path d='M-10.5 0 C-6.8 -7.6 6.8 -7.6 10.5 0 C6.8 7.6 -6.8 7.6 -10.5 0 Z' {S}/>"
            f"<path d='M-3.8 0 H3.8 M-2.4 -1.8 V1.8 M0 -1.8 V1.8 M2.4 -1.8 V1.8' {S.replace(str(sw), '1.3')}/></g>")
    soccer = (f"<g id='i-soccer'><circle r='8' {S}/><path d='M0 -3 L2.85 -.95 L1.8 2.45 H-1.8 L-2.85 -.95 Z' fill='{col}'/>"
              f"<path d='M0 -3 V-8 M2.85 -.95 L7.6 -2.5 M1.8 2.45 L4.6 6.6 M-1.8 2.45 L-4.6 6.6 M-2.85 -.95 L-7.6 -2.5' {S.replace(str(sw), '1.3')}/></g>")
    return dart + bike + ball + foot + soccer


ORDER = ["i-dart", "i-bike", "i-ball", "i-foot", "i-soccer"]


def icon_row(cx, y, gap, scale=1.0, dot=GREEN, r=1.9):
    xs = [cx + (i - 2) * gap for i in range(5)]
    k = {"i-dart": 1.3}   # de pijl oogt anders kleiner dan de ballen
    out = "".join(f"<use href='#{n}' xlink:href='#{n}' transform='translate({x:.1f} {y}) scale({scale * k.get(n, 1)})'/>"
                  for n, x in zip(ORDER, xs))
    out += "".join(f"<circle cx='{(xs[i] + xs[i + 1]) / 2:.1f}' cy='{y}' r='{r}' fill='{dot}'/>" for i in range(4))
    return out


def wordmark(cx, y, size=30):
    return (f"<text x='{cx}' y='{y}' text-anchor='middle' font-family='{FONT}' font-weight='800' font-size='{size}' "
            f"letter-spacing='1.5'><tspan fill='{SILVER}'>WISCON</tspan><tspan fill='{GREEN}'>SAN</tspan></text>")


def gaming(cx, y, size=10.5, col=SILVER2):
    return (f"<text x='{cx}' y='{y}' text-anchor='middle' font-family='{FONT}' font-weight='700' font-size='{size}' "
            f"letter-spacing='7' fill='{col}'>GAMING</text>")


def ws_badge():
    """1: badge — afgeronde rand houdt woordmerk en iconen bij elkaar."""
    body = (f"<rect x='3' y='3' width='274' height='118' rx='26' fill='#0f172a' stroke='{SLATE}' stroke-width='1.6'/>"
            f"<rect x='9' y='9' width='262' height='106' rx='21' fill='none' stroke='{SLATE2}' stroke-width='.8'/>"
            + wordmark(140, 50) + gaming(143, 68) + icon_row(140, 93, 46))
    return svg(280, 124, body, icons())


def ws_pill():
    """2: pill — de iconen staan in een groene pill-baan (knipoog naar de WisconStart-toggle)."""
    body = (wordmark(140, 34) + gaming(143, 52) +
            f"<rect x='20' y='66' width='240' height='36' rx='18' fill='#0f172a' stroke='{SLATE}' stroke-width='1.4'/>"
            + icon_row(140, 84, 46))
    return svg(280, 108, body, icons())


def ws_emblem():
    """3: rond embleem — tekst op de ring, iconen in het midden."""
    cx = cy = 80
    defs = icons() + (f"<path id='arcT' d='M{cx - 58} {cy} A58 58 0 0 1 {cx + 58} {cy}'/>"
                      f"<path id='arcB' d='M{cx - 62} {cy} A62 62 0 0 0 {cx + 62} {cy}'/>")
    body = (f"<circle cx='{cx}' cy='{cy}' r='76' fill='#0f172a' stroke='{SILVER2}' stroke-width='2.5'/>"
            f"<circle cx='{cx}' cy='{cy}' r='46' fill='none' stroke='{SLATE}' stroke-width='1.2'/>"
            f"<text font-family='{FONT}' font-weight='800' font-size='19' letter-spacing='3'>"
            f"<textPath href='#arcT' xlink:href='#arcT' startOffset='50%' text-anchor='middle'>"
            f"<tspan fill='{SILVER}'>WISCON</tspan><tspan fill='{GREEN}'>SAN</tspan></textPath></text>"
            f"<text font-family='{FONT}' font-weight='700' font-size='11' letter-spacing='6' fill='{SILVER2}'>"
            f"<textPath href='#arcB' xlink:href='#arcB' startOffset='50%' text-anchor='middle'>GAMING</textPath></text>"
            f"<circle cx='{cx - 70}' cy='{cy}' r='2.2' fill='{GREEN}'/><circle cx='{cx + 70}' cy='{cy}' r='2.2' fill='{GREEN}'/>"
            f"<use href='#i-dart' xlink:href='#i-dart' transform='translate({cx} {cy - 1}) scale(1.9)'/>"
            + "".join(f"<use href='#{n}' xlink:href='#{n}' transform='translate({x} {cy + 31}) scale(.62)'/>"
                      for n, x in zip(ORDER[1:], (cx - 27, cx - 9, cx + 9, cx + 27))))
    return svg(160, 160, body, defs)


LIGHT = {"#e2e8f0": "#475569", "#94a3b8": "#64748b", "#475569": "#94a3b8", "#334155": "#cbd5e1", "#0f172a": "#ffffff",
         "#0b1120": "#ffffff"}


def light(svg_text):
    """Versie voor een lichte achtergrond: zilver donkerder, vlakken wit (één vervang-ronde, geen kettingreacties)."""
    import re
    return re.sub("|".join(LIGHT), lambda m: LIGHT[m.group(0)], svg_text)


if __name__ == "__main__":
    ASSETS = OUT.parent
    final = {"logo_full": wd_c(), "logo_icon": wd_icon(), "wisconsan_gaming": ws_pill()}
    for name, txt in final.items():
        (ASSETS / f"{name}.svg").write_text(txt, encoding="utf-8")
        (ASSETS / f"{name}_light.svg").write_text(light(txt), encoding="utf-8")
    for name, fn in [("wd_a", wd_a), ("wd_b", wd_b), ("wd_c", wd_c), ("wd_icon", wd_icon),
                     ("ws_badge", ws_badge), ("ws_pill", ws_pill), ("ws_emblem", ws_emblem)]:
        (OUT / f"{name}.svg").write_text(fn(), encoding="utf-8")
    print("ok:", sorted(p.name for p in OUT.glob("*.svg")))
