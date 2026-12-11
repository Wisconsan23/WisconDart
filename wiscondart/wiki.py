"""Uitslagen en speelschema van het WK uit de Wikipedia-pagina (raw wikitext).

Gebruikt door de app (live, met cache) en door tools/fetch_results.py (GitHub Actions -> Supabase).
Koppeling op naam, niet op plek in de wikitext: twee spelers uit de loting ontmoeten elkaar in precies één
partij van het schema (de ronde volgt uit hun slotnummers), dus een uitslag of tijdstip valt altijd op de
juiste partij. Partijen waarvan de spelers nog niet bekend zijn, krijgen niets: nooit gokken.
"""
import re
import unicodedata
from datetime import datetime, timezone

import requests

URL = "https://en.wikipedia.org/w/index.php?title=2027_PDC_World_Darts_Championship&action=raw"
UA = "WisconDartBot/1.0 (private bracket pool; results poller)"   # Wikimedia vraagt een eigen UA
OFFSETS = [0, 64, 96, 112, 120, 124, 126]
SETS_TO_WIN = [3, 3, 4, 4, 5, 6, 7]
MONTHS = {m: i + 1 for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July",
                                          "August", "September", "October", "November", "December"])}


def fetch(timeout=20):
    r = requests.get(URL, headers={"User-Agent": UA}, timeout=timeout)
    r.raise_for_status()
    return r.text


_FOLD = str.maketrans({"ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "đ": "d", "Đ": "D", "ß": "ss", "æ": "ae", "œ": "oe"})


def norm(s):
    s = unicodedata.normalize("NFKD", s.translate(_FOLD))
    s = s.encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def team_name(raw):
    m = re.search(r"PDCFlag\|(.*?)\}\}", raw)
    if m:
        parts = m.group(1).split("|")
        t = next((p[4:] for p in parts if p.startswith("txt=")), None)
        return (t or parts[0]).strip()
    m = re.search(r"\[\[(?:[^\]|]*\|)?([^\]|]+)\]\]", raw)
    return m.group(1).strip() if m else ""


def match_of(x, y):
    """Partijnummer (0..126) waarin slots x en y elkaar treffen, of None."""
    if x is None or y is None or x == y:
        return None
    r = (x ^ y).bit_length() - 1
    return OFFSETS[r] + (x >> (r + 1)) if r <= 6 else None


def round_of(m):
    return next(r for r in range(6, -1, -1) if m >= OFFSETS[r])


# ---------------------------------------------------------------- uitslagen (bracket-blokken)

def parse(wikitext):
    """[(naamA, setsA, naamB, setsB)] uit alle bracket-blokken."""
    out = []
    for block in re.split(r"\{\{#invoke:bracket\|", wikitext)[1:]:
        block = block.split("\n}}", 1)[0]
        teams, scores = {}, {}
        for rd, n, val in re.findall(r"\|\s*RD(\d)-team(\d+)\s*=\s*(.*)", block):
            teams[(int(rd), int(n))] = team_name(val)
        for rd, n, val in re.findall(r"\|\s*RD(\d)-score(\d+)\s*=\s*([^|\n]*)", block):
            v = re.sub(r"<[^>]*>|'''", "", val).strip()
            scores[(int(rd), int(n))] = int(v) if v.isdigit() else None
        for (rd, n), a in teams.items():
            if n % 2 == 1 and (rd, n + 1) in teams:
                out.append((a, scores.get((rd, n)), teams[(rd, n + 1)], scores.get((rd, n + 1))))
    return out


def results_from(pairs, players):
    slot = {norm(p["name"]): p["slot"] for p in players}
    found, unknown, inferred = {}, set(), {}
    for a, sa, b, sb in pairs:
        if not a or not b or sa is None or sb is None:
            continue
        x, y = slot.get(norm(a)), slot.get(norm(b))
        if x is None or y is None:
            unknown.update(n for n, s in ((a, x), (b, y)) if s is None)
            continue
        m = match_of(x, y)
        if m is None:
            continue
        r = round_of(m)
        if max(sa, sb) != SETS_TO_WIN[r] or sa == sb:
            continue                           # nog bezig of onvolledig
        w, score = (x, f"{sa}-{sb}") if sa > sb else (y, f"{sb}-{sa}")
        found[m] = (w, score)
        # beide spelers hebben hun vorige partij gewonnen (ook bij een walkover zonder score in de bron)
        for rr in range(r, 0, -1):
            for p in (x, y):
                inferred[OFFSETS[rr - 1] + (p >> rr)] = (p, "w.o.")
    for m, v in inferred.items():
        found.setdefault(m, v)
    return found, unknown


def consistent(found):
    """Alleen uitslagen houden waarvan de winnaar via eerdere uitslagen echt in die partij kon staan."""
    ok = {}
    for m in sorted(found):
        r = round_of(m)
        w = found[m][0]
        if r > 0:
            child = OFFSETS[r - 1] + 2 * (m - OFFSETS[r]) + ((w >> r) & 1)
            if ok.get(child, (None,))[0] != w:
                continue
        ok[m] = found[m]
    return ok


def results(wikitext, players):
    """{partij: (winnaar_slot, score)} van alle uitgespeelde partijen."""
    found, _ = results_from(parse(wikitext), players)
    return consistent(found)


# ---------------------------------------------------------------- speelschema

def _cell_name(raw):
    raw = re.sub(r"^\s*style=\"[^\"]*\"\s*\|", "", raw)
    n = team_name(raw) if "[[" in raw or "PDCFlag" in raw else re.sub(r"'''|<[^>]*>", "", raw)
    return re.sub(r"\s+\d+(\.\d+)?\s*$", "", n).strip()     # gemiddelde achter de naam weghalen


def schedule(wikitext, players):
    """{partij: {"start": datetime (UTC, begin van de sessie), "order": volgnummer in het toernooi}}.

    Alleen partijen waarvan beide spelers in het schema staan en in de loting voorkomen."""
    slot = {norm(p["name"]): p["slot"] for p in players}
    sec = wikitext.split("==Schedule==", 1)
    if len(sec) < 2:
        return {}
    text = re.split(r"\n==[^=]", sec[1], maxsplit=1)[0]
    day = start = None
    out = {}
    for line in text.splitlines():
        if (d := re.search(r"title=\w+day, (\d{1,2}) (\w+) (\d{4})", line)):
            day = (int(d.group(3)), MONTHS.get(d.group(2)), int(d.group(1)))
            start = None
            continue
        if (s := re.search(r"session \((\d{1,2}):(\d{2})", line)) and line.lstrip().startswith("|+"):
            if day and day[1]:
                start = datetime(*day, int(s.group(1)), int(s.group(2)), tzinfo=timezone.utc)   # tijden in GMT
            continue
        row = re.match(r"\|\s*'''(\d+)'''\s*\|\|(.*)", line)
        if not row or start is None:
            continue
        cells = row.group(2).split("||")
        first = re.sub(r"^\s*rowspan=\"\d+\"\s*\|", "", cells[0]).strip()
        i = 1 if re.fullmatch(r"\d|QF|SF|F", first) else 0     # rondekolom staat alleen in de eerste rij van een blok
        if len(cells) < i + 3:
            continue
        x, y = slot.get(norm(_cell_name(cells[i]))), slot.get(norm(_cell_name(cells[i + 2])))
        m = match_of(x, y)
        if m is not None:
            out[m] = {"start": start, "order": int(row.group(1))}
    return out
