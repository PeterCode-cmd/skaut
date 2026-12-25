"""Wspolne narzedzia: sciezki, normalizacja nazwisk, pozycje."""

import pathlib, re, unicodedata, difflib

ROOT = pathlib.Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(ROOT))
from engine import czas as CZ

DATA = CZ._D
OUT = DATA / "scout"
TODAY = str(CZ.NOW.date())
_T = str.maketrans("łŁøØđĐßæı", "lLoOdDsai")


def norm(s):
    s = (
        unicodedata.normalize("NFKD", (s or "").translate(_T))
        .encode("ascii", "ignore")
        .decode()
        .lower()
        .replace("-", " ")
    )
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", "", s)).strip()


def sim(a, b):
    a, b = norm(a), norm(b)
    x, y = set(a.split()), set(b.split())
    r = difflib.SequenceMatcher(None, a, b).ratio()
    return max(r, 0.9 if x & y and max(map(len, x & y)) >= 4 else 0)


GROUPS = {
    "GK": "Bramkarz",
    "CB": "Środkowy obrońca",
    "FB": "Boczny obrońca",
    "CM": "Środkowy pomocnik",
    "AM": "Skrzydłowy / ofensywny",
    "ST": "Napastnik",
}
TM_POS = {
    "Goalkeeper": "GK",
    "Centre-Back": "CB",
    "Left-Back": "FB",
    "Right-Back": "FB",
    "Defensive Midfield": "CM",
    "Central Midfield": "CM",
    "Left Midfield": "AM",
    "Right Midfield": "AM",
    "Attacking Midfield": "AM",
    "Left Winger": "AM",
    "Right Winger": "AM",
    "Second Striker": "ST",
    "Centre-Forward": "ST",
}
FM_POS = {
    "Keeper": "GK",
    "Center Back": "CB",
    "Left Back": "FB",
    "Right Back": "FB",
    "Left Wing-Back": "FB",
    "Right Wing-Back": "FB",
    "Left Wing Back": "FB",
    "Right Wing Back": "FB",
    "Defensive Midfielder": "CM",
    "Central Midfielder": "CM",
    "Midfielder": "CM",
    "Attacking Midfielder": "AM",
    "Left Midfielder": "AM",
    "Right Midfielder": "AM",
    "Left Winger": "AM",
    "Right Winger": "AM",
    "Winger": "AM",
    "Striker": "ST",
    "Attacker": "ST",
    "Forward": "ST",
    "Defender": "CB",
}


def slot_group(p):
    """position_id FotMob (rzad/kolumna) -> grupa pozycji"""
    if p is None or p != p or p == 0:
        return None
    p = int(p)
    if p == 11:
        return "GK"
    if p in (32, 38, 51, 59, 52, 58, 62, 68, 31, 39, 71, 72, 78, 79):
        return "FB"
    if 33 <= p <= 37:
        return "CB"
    if 63 <= p <= 67 or 73 <= p <= 77:
        return "CM"
    if 81 <= p <= 89 or p in (94, 95, 96) or p in (101, 102, 103, 107, 108, 109):
        return "AM"
    if 104 <= p <= 106 or 113 <= p <= 117:
        return "ST"
    return None
