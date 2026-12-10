"""Vult ontbrekende wereldranglijstposities in data/players.json aan met de volledige PDC-ranglijst.

Bron: Wikipedia, Module:DartsRankings/data/PDC Rankings (de data achter de pagina 'PDC World Rankings', bijgehouden
vanaf de PDPA-ranglijst). Bevat alle spelers met een positie (ook buiten de top 64).
- Heeft een speler al een positie van zijn PDC-pagina, dan blijft die staan.
- Staat een speler niet op de lijst, dan krijgt hij 'unranked': true (de app toont dan 'Niet op de ranglijst').
Gebruik:  python tools/build_rankings.py
"""
import json
import re
import unicodedata
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
UA = "WisconDartBot/1.0 (private bracket pool; one-off ranking lookup)"
SRC = "Module:DartsRankings/data/PDC Rankings"


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"['’]", "", s).casefold().strip()


def main():
    r = requests.get("https://en.wikipedia.org/w/index.php", params={"title": SRC, "action": "raw"},
                     headers={"User-Agent": UA}, timeout=30)
    r.raise_for_status()
    text = r.text
    updated = re.search(r"data\.updated\s*=\s*\{\s*day\s*=\s*(\d+),\s*month\s*=\s*'(\w+)'\s*,\s*year\s*=\s*(\d+)", text)
    body = text[text.index("data.rankings = {"):text.index("data.rankingsold")]   # alleen de actuele lijst
    ranks = {norm(n): int(k) for n, k in re.findall(r'\{\s*"([^"]+)"\s*,\s*(\d+)\s*,', body)}
    assert len(ranks) > 150, "ranglijst lijkt onvolledig"

    pj = ROOT / "data" / "players.json"
    players = json.loads(pj.read_text(encoding="utf-8"))
    draw = json.loads((ROOT / "data" / "draw.json").read_text(encoding="utf-8"))["players"]
    filled, unranked = [], []
    for p in draw:
        info = players.setdefault(str(p["id"]), {})
        info.pop("unranked", None)
        if info.get("ranking"):
            continue
        k = ranks.get(norm(p["name"]))
        if k:
            info["ranking"] = k
            filled.append(f"{p['name']} #{k}")
        else:
            info["unranked"] = True
            unranked.append(p["name"])
    pj.write_text(json.dumps(players, ensure_ascii=False, indent=1), encoding="utf-8")
    if updated:
        print("Ranglijst van", " ".join(updated.groups()), f"({len(ranks)} spelers)")
    print("Aangevuld:", ", ".join(filled) or "-")
    print(f"Niet op de ranglijst ({len(unranked)}):", ", ".join(unranked))


if __name__ == "__main__":
    main()
