"""Vult ontbrekende spelersfoto's aan met vrij gelicenseerde portretten van Wikimedia Commons.

Alleen spelers zonder PDC-foto. De lijst hieronder is met de hand gecontroleerd (juiste speler, portret).
Draaien na tools/build_players.py:  python tools/add_photos.py
Bij elke foto bewaren we maker, licentie en bronpagina; de spelerskaart toont die (verplicht bij CC BY/BY-SA).
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PHOTOS = json.loads((ROOT / "data" / "photos_wikimedia.json").read_text(encoding="utf-8"))


def main():
    pf = ROOT / "data" / "players.json"
    players = json.loads(pf.read_text(encoding="utf-8"))
    draw = json.loads((ROOT / "data" / "draw.json").read_text(encoding="utf-8"))["players"]
    by_name = {p["name"]: str(p["id"]) for p in draw}
    n = 0
    for name, ph in PHOTOS.items():
        pid = by_name[name]
        info = players.setdefault(pid, {})
        if info.get("photo") and not info.get("photo_credit"):
            continue                      # PDC-foto gaat voor
        info["photo"] = ph["thumb"]
        info["photo_credit"] = {"artist": ph["artist"], "license": ph["license"], "page": ph["page"]}
        n += 1
    pf.write_text(json.dumps(players, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{n} foto's toegevoegd")


if __name__ == "__main__":
    main()
