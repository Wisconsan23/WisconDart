"""Vult 'highlights' (Opvallend dit jaar) in data/players.json met de 3 beste resultaten van 2026 per speler.

Bron: Wikipedia-wikitext (zelfde bron als de loting en de uitslagen).
- Tv-toernooien: de bracket met de finale (winnaar gecontroleerd tegen de infobox) -> winnaar, finalist, halvefinalisten.
- Pro Tour (Players Championships, European Tour, Challenge/Development Tour, Women's Series): winnaar en finalist.
Alleen wat letterlijk in de bron staat; niets erbij verzonnen. Geen resultaat -> lege lijst.

Gebruik:  python tools/build_highlights.py [cache-map]
"""
import json
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
UA = "WisconDartBot/1.0 (private bracket pool; one-off season summary)"
CACHE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".cache_wiki"

# (paginatitel, korte naam, gewicht). Gewicht bepaalt welke resultaten het zwaarst tellen.
EVENTS = [
    ("2026 PDC World Darts Championship", "WK 2025/26", 10),
    ("2026 World Matchplay", "World Matchplay", 8),
    ("2026 World Grand Prix (darts)", "World Grand Prix", 8),
    ("2026 UK Open", "UK Open", 8),
    ("2026 Grand Slam of Darts", "Grand Slam", 8),
    ("2026 Players Championship Finals", "Players Championship Finals", 8),
    ("2026 European Championship (darts)", "European Championship", 8),
    ("2026 Premier League Darts", "Premier League", 8),
    ("2026 World Series of Darts Finals", "World Series Finals", 6),
    ("2026 Bahrain Darts Masters", "Bahrain Masters", 5),
    ("2026 Saudi Arabia Darts Masters", "Saudi Arabia Masters", 5),
    ("2026 Nordic Darts Masters", "Nordic Masters", 5),
    ("2026 US Darts Masters", "US Masters", 5),
    ("2026 Australian Darts Masters", "Australian Masters", 5),
    ("2026 New Zealand Darts Masters", "New Zealand Masters", 5),
]
PRO_TOUR = "2026 PDC Pro Tour"
# sectiekop op de Pro Tour-pagina -> (naam per toernooi, gewicht)
# sectiekop op de Pro Tour-pagina -> (omschrijving, afkorting per toernooi, gewicht).
# Bewust anders genoemd dan de tv-toernooien, zodat 'Players Championship 22' (vloertoernooi) niet verward wordt
# met de Players Championship Finals (major).
TOUR_SECTIONS = {"Players Championships": ("Pro Tour-vloertoernooi", "PC", 3),
                 "European Tour": ("European Tour", "ET", 4),
                 "Challenge Tour": ("Challenge Tour", "CT", 1.5),
                 "Development Tour": ("Development Tour", "DT", 1.5),
                 "Women's Series": ("Women's Series", "WS", 1.5)}
RESULT = {3: "Winnaar", 2: "Finalist", 1: "Halve finale"}

FLAG = re.compile(r"PDCFlagR?\|([^|}]+)")   # ook {{#invoke:DartsRankings|PDCFlag|Naam}}


def wikitext(title):
    CACHE.mkdir(exist_ok=True)
    f = CACHE / (re.sub(r"[^\w]+", "_", title) + ".txt")
    if not f.exists():
        r = requests.get("https://en.wikipedia.org/w/index.php", params={"title": title, "action": "raw"},
                         headers={"User-Agent": UA}, timeout=30)
        r.raise_for_status()
        f.write_text(r.text, encoding="utf-8")
        time.sleep(1)
    return f.read_text(encoding="utf-8")


def brackets(text):
    """Alle bracket-sjablonen op de pagina, als (velden, rondelabels)."""
    out = []
    for m in re.finditer(r"\{\{\s*(?:#invoke:bracket\|)?\s*\d+TeamBracket", text):
        i = j = m.start()
        depth = 0
        while j < len(text):
            if text.startswith("{{", j):
                depth += 1; j += 2; continue
            if text.startswith("}}", j):
                depth -= 1; j += 2
                if depth == 0:
                    break
                continue
            j += 1
        body = text[i:j]
        fields = {(int(f.group(1)), f.group(2), int(f.group(3))): f.group(4)
                  for f in re.finditer(r"\|\s*RD(\d+)-(team|score)(\d+)\s*=\s*([^\n]*)", body)}
        labels = {int(f.group(1)): re.sub(r"[\'\[\]]", "", f.group(2)).strip()
                  for f in re.finditer(r"\|\s*RD(\d+)\s*=\s*([^\n]*)", body)}
        if fields:
            out.append((fields, labels))
    return out


def infobox_winner(text):
    m = re.search(r"^\|\s*winner\s*=\s*(.*)$", text, re.M)
    return name(m.group(1)) if m else None


def final_bracket(text):
    """De bracket met de finale van het hoofdtoernooi: laatste ronde heet 'Final', winnaar = winnaar uit de infobox."""
    champ = infobox_winner(text)
    for fields, labels in reversed(brackets(text)):
        last = max(k[0] for k in fields)
        label = re.sub(r"^\{\{nowrap\|(?:1=)?", "", labels.get(last, ""), flags=re.I)   # {{nowrap|Final ...}}
        if not label.lower().startswith("final"):
            continue
        res = bracket_results(fields)
        if res and (champ is None or max(res, key=res.get) == champ):
            return res
    return {}


def score(v):
    m = re.search(r"\d+", (v or "").replace("'''", ""))
    return int(m.group(0)) if m else None


def name(v):
    m = FLAG.search(v or "")
    if m:
        return m.group(1).strip()
    m = re.search(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", v or "")   # ook {{flagathlete|[[Naam]]|ENG}}
    return m.group(1).strip() if m else None


def bracket_results(fields):
    """-> {naam: 3/2/1} voor winnaar / finalist / halve finale."""
    last = max(k[0] for k in fields)
    out = {}
    a, b = name(fields.get((last, "team", 1))), name(fields.get((last, "team", 2)))
    sa, sb = score(fields.get((last, "score", 1))), score(fields.get((last, "score", 2)))
    if not (a and b) or sa is None or sb is None or sa == sb:
        return out                                     # finale nog niet gespeeld of onleesbaar
    win, lose = (a, b) if sa > sb else (b, a)
    out[win], out[lose] = 3, 2
    semis = [name(v) for (r, kind, _), v in fields.items() if r == last - 1 and kind == "team"]
    for s in semis:
        if s and s not in out:
            out[s] = 1
    return out


def tour_results(text):
    """Pro Tour-tabellen: winnaar (PDCFlagR) en finalist (PDCFlag) per rij, per sectie."""
    found = []   # (naam, resultaat, toernooinaam, gewicht)
    heads = [(m.start(), m.group(1).strip()) for m in re.finditer(r"^=+\s*([^=]+?)\s*=+\s*$", text, re.M)]
    for k, (pos, head) in enumerate(heads):
        if head not in TOUR_SECTIONS:
            continue
        label, abbr, w = TOUR_SECTIONS[head]
        end = heads[k + 1][0] if k + 1 < len(heads) else len(text)
        sec = text[pos:end]
        t0 = sec.find("{|")
        t1 = sec.find("\n|}", t0)
        if t0 < 0:
            continue
        for n, row in enumerate(sec[t0:t1].split("\n|-")[1:], 1):
            win = re.search(r"\{\{PDCFlagR\|([^|}]+)", row)
            rest = re.findall(r"\{\{PDCFlag\|([^|}]+)", row)
            no = re.search(r"#[^|\]]*?(\d+)\|(\d+)\]\]|^\s*\|\s*align=center\s*\|\s*(\d+)\s*$", row, re.M)
            num = next((g for g in (no.groups() if no else ()) if g), None)
            ev = (label, f"{abbr}{num}" if num else "")
            if win and rest:
                found.append((win.group(1).strip(), 3, ev, w))
                found.append((rest[0].strip(), 2, ev, w))
    return found


def main():
    pj = ROOT / "data" / "players.json"
    players = json.loads(pj.read_text(encoding="utf-8"))
    draw = json.loads((ROOT / "data" / "draw.json").read_text(encoding="utf-8"))["players"]
    by_name = {p["name"].casefold(): str(p["id"]) for p in draw}

    best = {}   # id -> [(sleutel, tekst)]
    report = []

    def add(nm, res, ev, w):
        """ev = naam van een tv-toernooi, of (omschrijving, nummer) voor een Pro Tour-toernooi."""
        pid = by_name.get(nm.casefold())
        if pid:
            label, num = ev if isinstance(ev, tuple) else (ev, "")
            best.setdefault(pid, []).append(((w * res, res, w), f"{RESULT[res]} {label}", num))

    for title, short, w in EVENTS:
        try:
            res = final_bracket(wikitext(title))
        except requests.RequestException as ex:
            report.append(f"  {short}: niet op te halen ({ex})")
            continue
        report.append(f"  {short}: " + (", ".join(f"{RESULT[v][0]}:{k}" for k, v in
                                               sorted(res.items(), key=lambda x: -x[1])) or "geen finale gevonden"))
        for nm, r in res.items():
            add(nm, r, short, w)

    tour = tour_results(wikitext(PRO_TOUR))
    report.append(f"  Pro Tour: {len(tour) // 2} finales")
    for nm, r, ev, w in tour:
        add(nm, r, ev, w)

    n = 0
    for pid, p in players.items():
        items = sorted(best.get(pid, []), key=lambda x: x[0], reverse=True)
        # dezelfde soort uitslag samenvoegen tot één regel, met de toernooinummers erbij (bv. 'PC22, PC31')
        order, nums = [], {}
        for _, txt, num in items:
            if txt not in nums:
                order.append(txt); nums[txt] = []
            if num:
                nums[txt].append(num)
        lines = []
        for txt in order:
            ns = sorted(nums[txt], key=lambda x: int(re.sub(r"\D", "", x) or 0))
            if not ns:
                lines.append(txt)
            elif len(ns) <= 3:
                lines.append(f"{txt} ({', '.join(ns)})")
            else:
                lines.append(f"{txt} ({len(ns)}×)")
        p["highlights"] = lines[:3]
        n += bool(lines)
    pj.write_text(json.dumps(players, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(report))
    print(f"{n} van {len(players)} spelers met hoogtepunten")


if __name__ == "__main__":
    main()
