"""Haalt WK-uitslagen op van Wikipedia (raw wikitext) en schrijft ze naar Supabase (tabel results).

Bron: https://en.wikipedia.org/wiki/2027_PDC_World_Darts_Championship. De bracket-blokken (16TeamBracket per sectie,
8TeamBracket voor de finaleweek) bevatten per partij twee namen met de gewonnen sets. Een partij telt als gespeeld
zodra de winnaar het benodigde aantal sets heeft (R1-R2: 3, R3-R4: 4, KF: 5, HF: 6, F: 7).

Koppeling op naam, niet op plek in de wikitext: twee spelers uit de loting ontmoeten elkaar in precies één
partij van het schema (de ronde volgt uit hun slotnummers), dus de uitslag valt altijd op de juiste plek.
Uitslagen die de admin handmatig heeft ingevoerd (source = 'admin') worden nooit overschreven.

Gebruik (GitHub Actions): SUPABASE_URL en SUPABASE_SERVICE_KEY als omgevingsvariabelen. --dry-run: alleen tonen.
"""
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
URL = "https://en.wikipedia.org/w/index.php?title=2027_PDC_World_Darts_Championship&action=raw"
UA = "WisconDartBot/1.0 (private bracket pool; results poller every 10 min)"   # Wikimedia vraagt een eigen UA
OFFSETS = [0, 64, 96, 112, 120, 124, 126]
SETS_TO_WIN = [3, 3, 4, 4, 5, 6, 7]


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def team_name(raw):
    m = re.search(r"PDCFlag\|(.*?)\}\}", raw)
    if m:
        parts = m.group(1).split("|")
        t = next((p[4:] for p in parts if p.startswith("txt=")), None)
        return (t or parts[0]).strip()
    m = re.search(r"\[\[(?:[^\]|]*\|)?([^\]|]+)\]\]", raw)
    return m.group(1).strip() if m else ""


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
        r = (x ^ y).bit_length() - 1          # ronde waarin deze twee elkaar treffen
        if r > 6:
            continue
        m = OFFSETS[r] + (x >> (r + 1))
        need = SETS_TO_WIN[r]
        if max(sa, sb) != need or sa == sb:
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
        r = next(r for r in range(6, -1, -1) if m >= OFFSETS[r])
        w = found[m][0]
        if r > 0:
            child = OFFSETS[r - 1] + 2 * (m - OFFSETS[r]) + ((w >> r) & 1)
            if ok.get(child, (None,))[0] != w:
                continue
        ok[m] = found[m]
    return ok


def main():
    dry = "--dry-run" in sys.argv
    players = json.loads((ROOT / "data" / "draw.json").read_text(encoding="utf-8"))["players"]
    r = requests.get(URL, headers={"User-Agent": UA}, timeout=30)
    r.raise_for_status()
    found, unknown = results_from(parse(r.text), players)
    found = consistent(found)
    if unknown:
        print("Onbekende namen (niet in draw.json):", ", ".join(sorted(unknown)))
    print(f"{len(found)} gespeelde partijen gevonden")
    if dry:
        for m, (w, s) in sorted(found.items()):
            print(m, players[w]["name"], s)
        return
    url, key = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
    h = {"apikey": key, **({"Authorization": f"Bearer {key}"} if key.startswith("eyJ") else {})}   # legacy of sb_secret_
    cur = requests.get(f"{url}/rest/v1/results", params={"select": "*"}, headers=h, timeout=30)
    cur.raise_for_status()
    existing = {row["match_no"]: row for row in cur.json()}
    rows = [{"match_no": m, "winner_slot": w, "score": s, "source": "wikipedia"} for m, (w, s) in found.items()
            if existing.get(m, {}).get("source") != "admin"
            and (existing.get(m, {}).get("winner_slot"), existing.get(m, {}).get("score")) != (w, s)]
    if rows:
        up = requests.post(f"{url}/rest/v1/results", params={"on_conflict": "match_no"}, json=rows,
                           headers={**h, "Prefer": "resolution=merge-duplicates"}, timeout=30)
        up.raise_for_status()
    print(f"{len(rows)} uitslagen bijgewerkt")


if __name__ == "__main__":
    main()
