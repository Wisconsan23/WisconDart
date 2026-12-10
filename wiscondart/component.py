"""Het klikbare bracket als st.components.v2-component (HTML/CSS/JS in static/)."""
from pathlib import Path

import streamlit as st

from . import bracket, config

STATIC = Path(__file__).resolve().parent / "static"
_bracket = st.components.v2.component(
    "wiscondart_bracket",
    html="",
    css=(STATIC / "bracket.css").read_text(encoding="utf-8"),
    js=(STATIC / "bracket.js").read_text(encoding="utf-8"),
)


def player_rows():
    info = bracket.players_info()
    return [{"s": p["slot"], "n": p["name"], "seed": p["seed"], "img": (info.get(p["id"]) or {}).get("photo")}
            for p in bracket.players()]


def render(*, key, picks, jokers, locked, rev, saved_t, results, on_picks, on_info):
    return _bracket(
        key=key,
        data={"players": player_rows(), "picks": picks, "jokers": jokers, "locked": locked, "rev": rev,
              "saved_t": saved_t, "results": {str(k): v for k, v in results.items()},
              "points": config.ROUND_POINTS, "joker_name": config.JOKER_NAME},
        on_picks_change=on_picks,
        on_info_change=on_info,
    )
