"""Instellingen van het spel. Pas hier punten, Joker-naam en deadline aan."""
from datetime import datetime, timezone

GAME_NAME = "WisconDart"            # werknaam van het spel
JOKER_NAME = "Dark Horse"          # naam van de Jokers (enkelvoud)
JOKER_NAME_PLURAL = "Dark Horses"  # meervoud, zoals in de UI getoond
N_JOKERS = 3
JOKER_BONUS = 25                   # vaste bonus per gewonnen partij van een Joker, elke ronde

# Punten per juist voorspelde winnaar, per ronde (R1 = 128 -> 64 ... finale)
ROUND_POINTS = [10, 20, 40, 80, 160, 320, 640]
ROUND_NAMES = ["Ronde 1", "Ronde 2", "Ronde 3", "Ronde 4", "Kwartfinale", "Halve finale", "Finale"]
ROUND_SHORT = ["R1", "R2", "R3", "R4", "KF", "HF", "F"]

# Deadline: start van de eerste partij (vr 11 dec 2026, 19:00 GMT = 20:00 NL). Moet gelijk zijn aan
# public.settings.deadline in Supabase (de database dwingt hem af, de app toont hem).
DEADLINE = datetime(2026, 12, 11, 19, 0, tzinfo=timezone.utc)

AUTOREFRESH_SECONDS = 120          # standings/uitslagen verversen automatisch
