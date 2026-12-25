import pandas as pd, numpy as np, warnings, json, pathlib

warnings.filterwarnings("ignore")
PL = 196
from . import czas as C_
from .czas import NOW

D = C_._D
E = D / "engine"
P = D / "processed"
DEMO = (D / "DEMO").is_file()  # demo: wymyslona liga z demo/generuj.py


def moze(f, kol):
    """tabela, bez ktorej silnik umie sie obejsc: gdy jej nie ma, pusta z tymi kolumnami"""
    return (
        pd.read_parquet(f)
        if f.is_file()
        else pd.DataFrame(
            {
                k: pd.Series(
                    dtype="object" if k in ("season", "date", "team_name", "name") else "float64"
                )
                for k in kol.split()
            }
        )
    )


LEAGUE = {
    196: "Ekstraklasa",
    146: "2. Bundesliga",
    48: "Championship",
    86: "Serie B",
    130: "MLS",
    38: "Bundesliga (Austria)",
    122: "Liga czeska",
    69: "Super League (Szwajcaria)",
    67: "Allsvenskan",
    59: "Eliteserien",
    252: "HNL (Chorwacja)",
    110: "Ligue 2",
    140: "LaLiga 2",
    189: "Liga I (Rumunia)",
    212: "NB I (Węgry)",
    182: "Superliga (Serbia)",
    136: "Liga cypryjska",
    197: "I liga",
    40: "Liga belgijska",
    57: "Eredivisie",
    61: "Liga Portugal",
    46: "Superliga (Dania)",
    71: "Süper Lig",
    135: "Super League (Grecja)",
    64: "Premiership (Szkocja)",
    55: "Serie A",
    54: "Bundesliga",
    53: "Ligue 1",
    47: "Premier League",
    87: "LaLiga",
}
if (D / "ligi.json").is_file():
    LEAGUE = {int(k): v for k, v in json.load(open(D / "ligi.json")).items()}


def slot(p):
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
    if 81 <= p <= 89 or p in (94, 95, 96, 101, 102, 103, 107, 108, 109):
        return "AM"
    if 104 <= p <= 106 or 113 <= p <= 117:
        return "ST"


G = ["GK", "CB", "FB", "CM", "AM", "ST"]
