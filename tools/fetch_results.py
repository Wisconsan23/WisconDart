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
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from wiscondart import wiki  # noqa: E402   (parser gedeeld met de app)


def main():
    dry = "--dry-run" in sys.argv
    players = json.loads((ROOT / "data" / "draw.json").read_text(encoding="utf-8"))["players"]
    text = wiki.fetch(timeout=30)
    found, unknown = wiki.results_from(wiki.parse(text), players)
    found = wiki.consistent(found)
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
