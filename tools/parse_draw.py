"""Leest de officiële WK-loting (Wikipedia-wikitext, bron: PDC-draw van 30 nov 2026) en schrijft data/draw.json.
Gebruik: python tools/parse_draw.py <wikitext-bestand>"""
import json, re, sys
from pathlib import Path

txt = Path(sys.argv[1]).read_text(encoding="utf-8")
draw = txt[txt.index("==Draw=="):txt.index("== Notes ==")]
sections = re.split(r"====Section (\d)====", draw)[1:]
players = []
for i in range(0, len(sections), 2):
    sec, body = int(sections[i]), sections[i + 1]
    for n in range(1, 17):
        seed = re.search(rf"\| RD1-seed{n:02d} *= *(.*)", body).group(1).strip()
        raw = re.search(rf"\|\s*RD1-team{n:02d} *= *(.*)", body).group(1)
        pf = re.search(r"\{\{PDCFlag\|(.*?)\}\}", raw)
        if pf:   # {{PDCFlag|Naam|...}} of {{PDCFlag|txt=Naam|flag=XXX|...}}
            team = pf.group(1)
            m = re.search(r"txt=([^|]+)", team)
            name = (m.group(1) if m else team.split("|")[0]).strip()
        else:    # {{flagicon|IRL}} [[Naam]]
            team = raw.replace("{{flagicon|", "flag=")
            name = re.search(r"\[\[([^\]|]+)", raw).group(1).strip()
        fm = re.search(r"flag=([A-Z]{3})", team)
        players.append({"slot": len(players), "section": sec, "name": name,
                        "seed": int(seed) if seed.isdigit() else None,
                        "qualifier": seed == "Q", "flag": fm.group(1) if fm else None})
assert len(players) == 128, len(players)
names = [p["name"] for p in players]
assert len(set(names)) == 128 and all(names), "dubbele/lege namen"
seeds = sorted(p["seed"] for p in players if p["seed"])
assert seeds == list(range(1, 33)), seeds
# standaard seedingposities: elke seed op een oneven slot (eerste speler van zijn partij)
assert all(p["slot"] % 2 == 0 for p in players if p["seed"])
for p in players:
    p["id"] = re.sub(r"[^a-z0-9]+", "-", p["name"].lower().replace("é", "e").replace("á", "a")).strip("-")
out = {"tournament": "PDC World Darts Championship 2026/27", "venue": "Alexandra Palace, London",
       "source": "Officiële loting 30-11-2026 (PDC), overgenomen uit en.wikipedia.org/wiki/2027_PDC_World_Darts_Championship",
       "first_match_utc": "2026-12-11T19:00:00Z", "players": players}
Path(__file__).resolve().parent.parent.joinpath("data", "draw.json").write_text(
    json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
for p in players:
    print(p["slot"], p["section"], p["seed"] or ("Q" if p["qualifier"] else ""), p["name"])
