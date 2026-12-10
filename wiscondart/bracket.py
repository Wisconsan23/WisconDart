"""Structuur van het schema en de puntentelling.

Partijen zijn genummerd 0..126: ronde 1 = 0..63, ronde 2 = 64..95, ronde 3 = 96..111, ronde 4 = 112..119,
kwartfinales = 120..123, halve finales = 124..125, finale = 126. Partij i van ronde r wordt gevoed door
partijen 2i en 2i+1 van ronde r-1; partij i van ronde 1 is slot 2i tegen slot 2i+1 uit de loting.
Een voorspelling (picks) is een lijst van 127 slotnummers (0..127) of None.
"""
import json
from functools import lru_cache
from pathlib import Path

from . import config

N_MATCHES = 127
SIZES = [64, 32, 16, 8, 4, 2, 1]
OFFSETS = [0, 64, 96, 112, 120, 124, 126]
DATA = Path(__file__).resolve().parent.parent / "data"


@lru_cache
def draw():
    return json.loads((DATA / "draw.json").read_text(encoding="utf-8"))


@lru_cache
def players_info():
    p = DATA / "players.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def players():
    return draw()["players"]


def round_of(m):
    for r in range(6, -1, -1):
        if m >= OFFSETS[r]:
            return r
    raise ValueError(m)


def mid(r, i):
    return OFFSETS[r] + i


def parent(m):
    r = round_of(m)
    return None if r == 6 else mid(r + 1, (m - OFFSETS[r]) // 2)


def children(m):
    r = round_of(m)
    i = m - OFFSETS[r]
    return None if r == 0 else (mid(r - 1, 2 * i), mid(r - 1, 2 * i + 1))


def quarter_matches(q):
    """De 31 partijen van kwart q (0..3): ronde 1 t/m de kwartfinale."""
    return [mid(r, i) for r in range(5) for i in range(SIZES[r] // 4 * q, SIZES[r] // 4 * (q + 1))]


FINAL_WEEK_ONLY = [124, 125, 126]   # halve finales + finale (de kwartfinales horen ook bij een kwart)


def entrants(m, picks):
    """Wie staat er volgens deze picks in partij m (slot of None)."""
    ch = children(m)
    if ch is None:
        i = m
        return 2 * i, 2 * i + 1
    return picks[ch[0]], picks[ch[1]]


def normalize(picks):
    """Lengte 127, ints of None, en zonder inconsistente keuzes (winnaar moet een van de twee deelnemers zijn)."""
    p = [None] * N_MATCHES
    for m, v in enumerate((picks or [])[:N_MATCHES]):
        p[m] = int(v) if isinstance(v, (int, float)) and 0 <= int(v) < 128 else None
    for m in range(N_MATCHES):
        if p[m] is not None and p[m] not in entrants(m, p):
            p[m] = None
    return p


def missing(picks, jokers):
    """Wat ontbreekt er nog: {'Kwart 1': 3, ..., 'Finaleweek': 1, 'Jokers': 1}."""
    p = normalize(picks)
    out = {}
    for q in range(4):
        n = sum(p[m] is None for m in quarter_matches(q))
        if n:
            out[f"Kwart {q + 1}"] = n
    n = sum(p[m] is None for m in FINAL_WEEK_ONLY)
    if n:
        out["Finaleweek"] = n
    nj = config.N_JOKERS - len(valid_jokers(jokers))
    if nj:
        out[config.JOKER_NAME_PLURAL] = nj
    return out


def valid_jokers(jokers):
    seeded = {pl["slot"] for pl in players() if pl["seed"]}
    out = []
    for j in jokers or []:
        if isinstance(j, int) and 0 <= j < 128 and j not in seeded and j not in out:
            out.append(j)
    return out[:config.N_JOKERS]


# ---------------------------------------------------------------- uitslagen en punten

def actual_entrants(m, results):
    ch = children(m)
    if ch is None:
        return 2 * m, 2 * m + 1
    return results.get(ch[0]), results.get(ch[1])


def eliminated(results):
    """Slots die al een partij verloren hebben."""
    out = set()
    for m, w in results.items():
        a, b = actual_entrants(m, results)
        for s in (a, b):
            if s is not None and s != w:
                out.add(s)
    return out


def score(picks, jokers, results):
    """Punten van één bracket. results: {match_no: winner_slot}."""
    p = normalize(picks)
    js = set(valid_jokers(jokers))
    per_round = [0] * 7
    correct = [0] * 7
    for m, w in results.items():
        r = round_of(m)
        if p[m] is not None and p[m] == w:
            per_round[r] += config.ROUND_POINTS[r]
            correct[r] += 1
    joker_pts = {j: 0 for j in js}
    for m, w in results.items():
        if w in js:
            joker_pts[w] += config.JOKER_BONUS
    bracket_pts = sum(per_round)
    total = bracket_pts + sum(joker_pts.values())
    return {"total": total, "bracket": bracket_pts, "per_round": per_round, "correct": correct,
            "joker": sum(joker_pts.values()), "joker_detail": joker_pts, "max": max_possible(p, js, results)}


def max_possible(p, js, results):
    """Exact het hoogst haalbare totaal, gegeven de uitslagen tot nu toe (boom-DP over mogelijke winnaars)."""
    best = {}   # match -> {winnaar: max punten in de deelboom van die partij}
    for m in range(N_MATCHES):
        r = round_of(m)
        ch = children(m)
        if ch is None:
            opts = {2 * m: 0, 2 * m + 1: 0}
        else:
            A, B = best[ch[0]], best[ch[1]]
            ma, mb = max(A.values()), max(B.values())
            opts = {w: v + mb for w, v in A.items()}
            opts.update({w: v + ma for w, v in B.items()})
        if m in results:
            w = results[m]
            opts = {w: opts.get(w, 0)} if w in opts else {w: 0}
        best[m] = {w: v + (config.ROUND_POINTS[r] if p[m] == w else 0) + (config.JOKER_BONUS if w in js else 0)
                   for w, v in opts.items()}
    return max(best[N_MATCHES - 1].values())


def name(slot):
    return players()[slot]["name"] if slot is not None else ""
