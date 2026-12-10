"""Zet de ruwe spelerdata van pdc.tv (verzameld met tools/scrape_players.js in de browser) om naar data/players.json.

Gebruik: python tools/build_players.py <ruwe-dump.json>
Alleen wat de PDC-pagina zelf toont komt erin; ontbreekt iets, dan blijft het veld leeg (nooit aangevuld).
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def slug(n):
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower().replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", n).strip("-")


def main():
    raw = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    raw = {r["id"]: r for r in (raw.values() if isinstance(raw, dict) else raw)}
    players = json.loads((ROOT / "data" / "draw.json").read_text(encoding="utf-8"))["players"]
    out, missing = {}, []
    for p in players:
        s = slug(p["name"])
        r = raw.get(s) or {}
        if not r.get("ok"):
            missing.append(p["name"])
            out[p["id"]] = {"url": None}
            continue
        walk = " – ".join(x for x in (r.get("song"), r.get("artist")) if x) or None
        titles = []
        for key, label in (("tp", "Premier-titels"), ("tw", "World Series-titels"), ("tt", "ProTour-titels")):
            if r.get(key) not in (None, ""):
                titles.append(f"{label}: {r[key]}")
        out[p["id"]] = {
            "url": f"https://www.pdc.tv/players/{s}",
            "photo": r.get("photo"),
            "nickname": r.get("nick"),
            "country": r.get("country"),
            "ranking": int(r["rank"]) if (r.get("rank") or "").isdigit() else None,
            "walk_on": walk,
            "titles": titles,
            "highlights": [],   # de PDC-spelerpagina toont geen seizoensresultaten; leeg laten i.p.v. gokken
        }
    (ROOT / "data" / "players.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(players) - len(missing)} spelers met PDC-data; zonder pagina: {', '.join(missing) or '-'}")


if __name__ == "__main__":
    main()
