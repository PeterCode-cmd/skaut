"""Zegar projektu: jedno miejsce, z ktorego silnik, panel i testy biora date i sezon.

"Dzisiaj" to dzien po ostatnim rozegranym meczu w danych, a nie data z kalendarza: gdy dane sa stare, okna "ostatnie 4 miesiace" maja pasowac do danych.
engine.pipeline na starcie liczy date z data/processed i zapisuje ja w data/engine/app/stan.json; panel czyta te sama, z ktora policzono silnik.
Zmienna SCOUT_DATA wskazuje inny folder z danymi (np. demo/data).
Zmienna SCOUT_DATE=RRRR-MM-DD wymusza inny dzien: mecze pozniejsze sa wtedy pomijane (engine/merge.py).
"""

import json, os, pathlib
import pandas as pd

_D = pathlib.Path(
    os.environ.get("SCOUT_DATA") or pathlib.Path(__file__).resolve().parents[1] / "data"
).resolve()
# folder z danymi; demo ma wlasny
STAN = _D / "engine/app/stan.json"
MIES = [
    "stycznia",
    "lutego",
    "marca",
    "kwietnia",
    "maja",
    "czerwca",
    "lipca",
    "sierpnia",
    "września",
    "października",
    "listopada",
    "grudnia",
]
MIAN = [
    "styczeń",
    "luty",
    "marzec",
    "kwiecień",
    "maj",
    "czerwiec",
    "lipiec",
    "sierpień",
    "wrzesień",
    "październik",
    "listopad",
    "grudzień",
]


def policz():
    """data z danych i sezon, w ktorym Ekstraklasa rozegrala co najmniej jedna pelna kolejke (na poczatku lipca trwa jeszcze poprzedni)"""
    m = pd.read_parquet(
        _D / "processed/matches.parquet", columns=["competition_id", "season", "date", "status"]
    )
    m = m[m.status == "finished"]
    d = [m.date.astype(str).str[:10].max()]
    for f in ("topleagues_matches", "cups_matches"):
        if (_D / f"processed/{f}.parquet").is_file():
            q = pd.read_parquet(_D / f"processed/{f}.parquet", columns=["date", "status"])
            d.append(q[q.status == "finished"].date.astype(str).str[:10].max())
    w = os.environ.get("SCOUT_DATE")
    now = pd.Timestamp(w) if w else pd.Timestamp(max(d)) + pd.Timedelta(days=1)
    e = m[(m.competition_id == 196) & (pd.to_datetime(m.date) <= now)]
    n = e.groupby("season").size()
    return dict(data=str(now.date()), y=int(max(s for s in n.index if n[s] >= 9)[:4]))


def zapisz():
    s = policz()
    STAN.parent.mkdir(parents=True, exist_ok=True)
    json.dump(s, open(STAN, "w"))
    return s


def _stan():
    w = os.environ.get("SCOUT_DATE")
    if STAN.is_file():
        s = json.load(open(STAN))
        if not w or s["data"] == w:
            return s
    return policz()


_s = _stan()
NOW = pd.Timestamp(_s["data"])
Y = _s["y"]  # Y = rok, w ktorym zaczal sie biezacy sezon
_t = pd.Timestamp
YC = (
    NOW.year if NOW.month >= 4 else NOW.year - 1
)  # sezon lig grajacych wiosna-jesien (MLS, Skandynawia)
S0, S1 = _t(Y, 7, 1), _t(Y - 1, 7, 1)  # poczatek biezacego i poprzedniego sezonu
SEZ, SEZ1 = f"{Y}/{Y+1}", f"{Y-1}/{Y}"
SEZC, SEZC1 = str(YC), str(YC - 1)
TERAZ = [SEZ, SEZC]
lab = lambda y: f"{int(y)}/{(int(y)+1)%100:02d}"
TRZY = _t(Y - 3, 6, 1)  # transfery z ostatnich trzech sezonow z kawalkiem
ILE = lambda n: NOW - pd.Timedelta(days=n)
# migawki co pol roku od poczatku danych; ostatnia to dzis. Okna testowe: trzy ostatnie z co najmniej 150 dniami wyniku, uczone rok wczesniej
_h = [
    _t(y, m, 1)
    for y in range(2023, NOW.year + 1)
    for m in (1, 7)
    if _t(2023, 7, 1) <= _t(y, m, 1) <= NOW - pd.Timedelta(days=30)
]
SNAP = [str(d.date()) for d in _h] + [str(NOW.date())]
_r = lambda d: str((d - pd.DateOffset(years=1)).date())
CUT = [(str(d.date()), _r(d)) for d in _h if (NOW - d).days >= 150][-3:]
PELNE = [d for d in _h if (NOW - d).days >= 350][
    -1
]  # ostatnia migawka z prawie pelnym rokiem wyniku
# kontrakt "na wykonczeniu": do najblizszego 30 czerwca
KON = _t(NOW.year + (NOW.month > 6), 6, 30)
KONS = str(KON.date())
KONM = KON.year * 100 + 6
KONT = f"czerwca {KON.year}"
kiedy = lambda c: "zimą" if str(c)[5:7] in ("11", "12", "01", "02") else "latem"
RUNDA = f"jesień {Y}" if NOW.month >= 7 else f"sezon {lab(Y)}"
PANEL = dict(
    demo=(_D / "DEMO").is_file(),
    data=str(NOW.date()),
    dzis=f"{NOW.day}.{NOW.month:02d}.{NOW.year}",
    mies=f"{MIAN[NOW.month-1]} {NOW.year}",
    sez=SEZ,
    sezc=SEZC,
    kon=KONS,
    konm=KONM,
    kont=KONT,
    kony=KON.year,
    od3=Y - 3,
    y1=Y - 1,
    rok=NOW.year,
)
if __name__ == "__main__":
    print(zapisz())
    print(dict(CUT=CUT, PELNE=PELNE, SNAP=SNAP, SEZ=SEZ, YC=YC, S0=S0, KON=KONS))
