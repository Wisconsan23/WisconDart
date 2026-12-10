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


PREFIX = "https://images.gc.pdcservices.co.uk/fit-in/600x600/"
EMPTY = {"", "null", "n/a", "-", "none"}
# spelers waarvan de PDC-pagina een afwijkend adres heeft
URL_SLUG = {"william-oconnor": "william-o-connor", "beau-greaves": "beau-greaves-36640", "jimmy-van-schie": "jimmy-van-schie-2713",
            "charlie-manby": "charlie-manby-38279", "alexander-merkx": "alexander-merkx-33768", "tom-sykes": "tom-sykes-32627"}
KEYS = ["id", "photo", "nick", "country", "rank", "artist", "song", "tp", "tw", "tt"]


def clean(v):
    return None if v is None or str(v).strip().lower() in EMPTY else str(v).strip()


def main():
    raw = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = list(raw.values())
    rows = {}
    for r in raw:   # compacte lijst-vorm (zie scrape_players.js) of dicts
        r = dict(zip(KEYS, r)) if isinstance(r, list) else r
        rows[r["id"]] = r
    players = json.loads((ROOT / "data" / "draw.json").read_text(encoding="utf-8"))["players"]
    out, missing = {}, []
    for p in players:
        s = slug(p["name"])
        r = rows.get(s)
        if not r:
            missing.append(p["name"])
            out[p["id"]] = {}
            continue
        photo = clean(r.get("photo"))
        if photo and photo.startswith("~"):
            photo = PREFIX + photo[1:]
        if photo and "player-profile-fallback" in photo:
            photo = None          # PDC heeft geen foto: onze eigen fallback-avatar tonen
        walk = " – ".join(x for x in (clean(r.get("song")), clean(r.get("artist"))) if x) or None
        counts = [(label, clean(r.get(k))) for k, label in (("tp", "Premier"), ("tw", "World Series"), ("tt", "ProTour"))]
        titles = [f"{c}× {label}" for label, c in counts if c and c.isdigit() and int(c) > 0]
        if not titles and all(c == "0" for _, c in counts):
            titles = ["Nog geen PDC-titels"]
        rank = clean(r.get("rank"))
        out[p["id"]] = {
            "url": f"https://www.pdc.tv/players/{URL_SLUG.get(s, s)}",
            "photo": photo,
            "nickname": clean(r.get("nick")),
            "country": clean(r.get("country")),
            "ranking": int(rank) if rank and rank.isdigit() else None,
            "walk_on": walk,
            "titles": titles,
            "highlights": [],   # PDC toont geen seizoensresultaten; daarna tools/build_highlights.py draaien (Wikipedia)
        }
    (ROOT / "data" / "players.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(players) - len(missing)} spelers met PDC-data; zonder PDC-pagina: {', '.join(missing) or '-'}")


if __name__ == "__main__":
    main()
