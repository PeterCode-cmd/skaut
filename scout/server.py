"""Lokalny serwer panelu:  .venv/bin/python -m scout.server  ->  http://127.0.0.1:8765"""

import warnings

warnings.filterwarnings("ignore")
import json, pickle, math, re, numpy as np, pandas as pd
from fastapi import FastAPI, HTTPException, Body
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from .common import *
from .search import parse, find, VEC, dist
from . import fields as FD
from . import advice as AD
from engine import base as EB
from engine.build import tX
from engine import m_minutes as MM
from scipy.stats import norm as NORM

A = DATA / "engine/app"
J = lambda f: json.load(open(A / f))
app = FastAPI(title="Skaut")
app.add_middleware(GZipMiddleware)
import time as _time

_WEB = ROOT / "scout/web"
_T0 = int(_time.time())
_ver = [0, ""]


def version():
    """zmienia sie po restarcie serwera i po kazdej zmianie plikow strony; otwarta karta sama sie wtedy odswiezy"""
    if _time.time() - _ver[0] > 1:
        _ver[:] = [_time.time(), f"{_T0}-{max(int(f.stat().st_mtime) for f in _WEB.iterdir())}"]
    return _ver[1]


@app.middleware("http")
async def fresh(rq, nxt):
    r = await nxt(rq)
    p = rq.url.path
    if p.startswith("/api/"):
        r.headers["x-skaut"] = version()
        r.headers["cache-control"] = "no-store"
    elif p.startswith(("/photos", "/images")):
        r.headers["cache-control"] = "public, max-age=86400"
    else:
        r.headers["cache-control"] = "no-cache"
    return r


FEE = J("fee.json")
BIO = J("bio.json")
P = J("players.json")
ZAS = J("reach.json")
for p in P:
    p["fl"] = (BIO.get(str(p["id"])) or {}).get("fl")
    p["zas"] = None if p["ek"] else ZAS.get(str(p["id"]))
BY = {p["id"]: p for p in P}
CASES = J("cases.json")
SEAS = J("seasons.json")
VALS = J("values.json")
MOVES = J("moves.json")
LG = {int(k): v for k, v in J("leagues.json").items()}
EXT = {int(k): v for k, v in J("extras.json").items()}
for _i, _v in EXT.items():  # europejskie puchary jako osobne wiersze historii
    for _r in SEAS.get(
        str(_i), []
    ):  # oficjalne xG sezonow, w ktorych FotMob go nie ma; tylko gdy minuty sie zgadzaja
        _o = (_v.get("ox") or {}).get(_r[0]) if _r[1] == "Ekstraklasa" and _r[6] is None else None
        if _o and _r[3] and abs(_o[0] - _r[3]) <= 0.08 * _r[3] + 10:
            _r[6], _r[7] = _o[1], _o[2] if _r[7] is None else _r[7]
    if "cs" in _v:
        SEAS[str(_i)] = sorted(SEAS.get(str(_i), []) + _v["cs"], key=lambda r: r[0])
for _i, _z in J("iliga_seasons.json").items():  # sezony w I lidze dopisane do historii gracza
    SEAS[_i] = sorted(
        SEAS.get(_i, [])
        + [
            [a[:5] + "20" + a[5:], "I liga", ap, m, g, None, None, None, None, c]
            for a, c, ap, m, g in _z
        ],
        key=lambda r: r[0],
    )
KAD = json.load(open(DATA / "engine/app/kadry.json"))
CUR = (
    pd.read_pickle(DATA / "engine/cur.pkl")
    .drop_duplicates("player_id")
    .set_index("player_id", drop=False)
)
EN = pickle.load(open(DATA / "engine/engine.pkl", "rb"))
clean = lambda o: (
    {k: clean(v) for k, v in o.items()}
    if isinstance(o, dict)
    else (
        [clean(v) for v in o]
        if isinstance(o, list)
        else None if isinstance(o, float) and not math.isfinite(o) else o
    )
)
from engine.needs import rows as nrows, X as nX

NE = pickle.load(open(DATA / "engine/needs.pkl", "rb"))
NREP = json.load(open(DATA / "engine/needs_report.json"))
REP = {
    k: clean(json.load(open(DATA / f"engine/{k}_report.json")))
    for k in ("market", "level", "strength", "rating", "minutes", "reach", "fee")
}
MIN = pickle.load(open(DATA / "engine/minutes.pkl", "rb"))
BUY = {int(k): np.array(v, float) for k, v in REP["minutes"].pop("wejscia").items()}
MT = pd.read_parquet(DATA / "engine/matches.parquet")
MT["date"] = pd.to_datetime(MT.date)
_n = MT[MT.date >= CZ.ILE(326)].sort_values("date")
_u = (
    pd.concat(
        [
            _n[["date", "home_id", "home", "competition_id"]].set_axis(
                ["d", "t", "n", "c"], axis=1
            ),
            _n[["date", "away_id", "away", "competition_id"]].set_axis(
                ["d", "t", "n", "c"], axis=1
            ),
        ]
    )
    .sort_values("d")
    .drop_duplicates("t", keep="last")
    .set_index("t")
)
TN = _u.n.to_dict()
TL = _u.c.to_dict()
TS = pd.read_parquet(DATA / "engine/teams.parquet")
TS["y"] = TS.season.str[:4].astype(int)
TS = (
    TS.sort_values("y")
    .drop_duplicates(["competition_id", "team_id"], keep="last")
    .set_index(["competition_id", "team_id"])
    .strength.to_dict()
)
TM = EN["tm"]
LM = EN["lm"]
CLUBS = [
    dict(
        id=int(t),
        name=n,
        lig=int(TL[t]),
        league=EB.LEAGUE[TL[t]],
        L=LG[TL[t]]["L"],
        lv=float(TM.get((TL[t], t), LM[TL[t]] - 0.2)),
    )
    for t, n in TN.items()
    if TL[t] in LG and TL[t] not in (212, 197)
]
CLUBS.sort(key=lambda c: (-c["L"], -c["lv"]))
CB = {c["id"]: c for c in CLUBS}
PH = DATA / "photos"
IMG = DATA / "images"
NOTES = DATA / "notes.json"


def pic(kind, i):
    if i is None:
        return None
    for e in ("jpg", "jpeg", "png", "webp", "svg"):
        if (PH / kind / f"{i}.{e}").is_file():
            return f"/photos/{kind}/{i}.{e}"
    k = {"clubs": "teams"}.get(kind, kind)
    if (IMG / k / f"{i}.png").is_file():
        return f"/images/{k}/{i}.png"


_all = (
    pd.concat(
        [
            MT[["date", "home_id", "home"]].set_axis(["d", "t", "n"], axis=1),
            MT[["date", "away_id", "away"]].set_axis(["d", "t", "n"], axis=1),
        ]
    )
    .sort_values("d")
    .drop_duplicates("t", keep="last")
    .set_index("t")
    .n.to_dict()
)
for p in P:
    p["club"] = p["club"] or _all.get(p["team"])
    p["photo"] = pic("players", p["id"])
    p["crest"] = pic("clubs", p["team"])
    p["league"] = EB.LEAGUE.get(p["lig"])
_e = pd.read_parquet(
    DATA / "engine/pm.parquet",
    columns=["season", "competition_id", "player_id", "position_id", "minutes"],
    filters=[("competition_id", "==", 196), ("season", "==", CZ.SEZ)],
)
_e = _e[_e.position_id > 0]
POSM = {
    k: [
        [int(a // 10), int(a % 10), int(m)]
        for a, m in g.groupby("position_id").minutes.sum().sort_values(ascending=False).items()
    ]
    for k, g in _e.groupby("player_id")
}
_s = pd.read_parquet(DATA / "engine/shots.parquet")
_s = _s[_s.season.isin(CZ.TERAZ) & _s.player_id.isin(BY) & (_s.result != "OwnGoal")]
SHOT = {
    k: [
        [
            round(float(a), 1),
            round(float(b), 1),
            None if x != x else round(float(x), 2),
            r,
            t,
            int(m),
        ]
        for a, b, x, r, t, m in zip(g.x, g.y, g.xg, g.result, g.situation, g.minute)
    ]
    for k, g in _s.groupby("player_id")
}

DT = FD.Data(P, J("detail.json"))
DT.clubs = {p["team"]: p["club"] for p in P if p["ek"] and p["team"]}
_m = lambda p: (
    p["lvl"] if p["lvl"] is not None else p["own"] if p["g"] == "GK" or p["mk"] is None else p["mk"]
)
_c = CUR[(CUR.mins >= 450) & (CUR.pg != "GK")]
_zs = _c.lvl + REP["minutes"]["skala"]["na_gola"] * _c.L
_gl = (_zs.groupby(_c.pg).rank(pct=True) * 100).to_dict()
DT.mkt = np.array(
    [_gl[p["id"]] if p["id"] in _gl else np.nan if _m(p) is None else float(_m(p)) for p in P],
    float,
)  # do kolejnosci: miejsce wsrod WSZYSTKICH graczy bazy na pozycji. Skala Ekstraklasy konczy sie na 99 i sklejala najlepszych
for p, d, m in zip(P, DT.D, DT.main):
    p["foot"] = d.get("foot")
    p["fs"] = d.get("fs")
    p["height"] = d.get("height")
    p["contract"] = d.get("contract")
    p["caps"] = d.get("caps")
    p["now"] = d.get("now")
    p["mainpos"] = m
    p["posx"] = [
        [FD.POS[k], v] for k, v in sorted(DT.pos[DT.ix[p["id"]]].items(), key=lambda t: -t[1])
    ]
GAPQ = np.quantile([p["gap"] for p in P if p["gap"] is not None and p["ek"]], [0.2, 0.8])
UPB = float(np.mean([p["up"] for p in P if p["ek"] and p["up"] is not None]))
OUTB = float(np.mean([p["out"] for p in P if p["ek"] and p["out"] is not None]))
LIGHT = [
    "fl",
    "mk",
    "id",
    "name",
    "age",
    "g",
    "pos",
    "side",
    "ek",
    "lig",
    "league",
    "team",
    "club",
    "nat",
    "value",
    "mins",
    "share",
    "lvl",
    "lo",
    "hi",
    "own",
    "form",
    "gap",
    "q",
    "up",
    "out",
    "ppl",
    "contract",
    "zas",
    "sg",
    "sa",
    "sn",
    "photo",
    "crest",
    "foot",
    "height",
    "mainpos",
    "apps",
    "caps",
    "loan",
    "was",
]


def light(p):
    r = {k: p.get(k) for k in LIGHT}
    r["role"] = max(p["roles"], key=p["roles"].get) if p["roles"] else None
    return r


WZOR = max(
    (p for p in P if p["ek"] and p["g"] == "ST" and p["mins"] >= 450 and p["value"]),
    key=lambda p: p["value"],
)["name"].split()[
    -1
]  # przyklad do podpowiedzi 'ktos jak ...'


@app.get("/api/players")
def players():
    return dict(
        generated=TODAY,
        stan={**CZ.PANEL, "wzor": WZOR},
        n=len(P),
        upb=UPB,
        players=[light(p) for p in P if p["ek"]],
    )


def order(sort, dr, F_):
    if sort == "name":
        v = np.argsort(np.argsort([p["name"] for p in P])).astype(float)
    elif sort in FD.F:
        v = DT.V[sort].copy()
    elif sort == "level":
        v = DT.mkt.copy()
    elif sort == "sim" and F_["dist"] is not None:
        v = -F_["dist"]
    else:
        v = F_["score"]
    v = np.where(np.isnan(v), -np.inf, v * (1 if dr >= 0 else -1) if False else v)
    k = np.where(np.isinf(v), np.inf, -v if dr < 0 else v)
    return np.argsort(k, kind="stable")


def cond_ok(c):
    """przyjmujemy tylko znane pola i proste wartosci"""
    if not isinstance(c, dict) or c.get("f") not in {**FD.F, **FD.CAT, "any": 1}:
        raise HTTPException(400, "Nieznany warunek")
    o = {
        k: c[k]
        for k in (
            "f",
            "m",
            "lo",
            "hi",
            "in",
            "all",
            "no",
            "nice",
            "strict",
            "min",
            "q",
            "of",
            "extra",
        )
        if c.get(k) is not None
    }
    for k in ("lo", "hi", "min"):
        if k in o:
            try:
                o[k] = float(o[k])
            except (TypeError, ValueError):
                raise HTTPException(400, "Wartość musi być liczbą")
    if "of" in o:
        o["of"] = [cond_ok(x) for x in o["of"][:4]]
    if c["f"] in FD.F and "lo" not in o and "hi" not in o:
        return None
    if "in" in o and not o["in"]:
        return None
    return o


def val(i, c):
    f = c["f"]
    if f in FD.F:
        v = FD.fmt(f, DT.V[f][i])
        q = DT.pct(f, c.get("g", ""))
        return v + (
            f" ({q[i]:.0f} pct.)" if c.get("m") == "p" and q is not None and q[i] == q[i] else ""
        )
    return ""


@app.get("/api/fields")
def fields():
    used = lambda k: [x for x in k]
    n = pd.Series([p["nat"] for p in P]).value_counts()
    return dict(
        fields=[
            {**f, "n": int((~np.isnan(DT.V[k])).sum()), "hist": DT.hist.get(k, {})}
            for k, f in FD.F.items()
        ],
        pos=FD.POS,
        foot=FD.FOOT,
        nat=[[k, FD.NATPL.get(k, k), int(v)] for k, v in n.items() if k],
        reg=[[k, v[0]] for k, v in FD.REG.items()],
        lig=[
            [int(k), EB.LEAGUE[int(k)], int(v), LG.get(int(k), {}).get("L")]
            for k, v in pd.Series(DT.lig).value_counts().items()
        ],
        club=[[k, v] for k, v in sorted(DT.clubs.items(), key=lambda t: t[1])],
    )


@app.get("/api/parse")
def do_parse(q: str = ""):
    r = parse(q[:400], DT)
    s = r["similar"]
    return clean({**r, "similar": dict(id=s, name=BY[s]["name"]) if s else None})


@app.post("/api/find")
def do_find(d: dict = Body(...)):
    C = [c for c in (cond_ok(x) for x in (d.get("conds") or [])[:40]) if c]
    sim = d.get("similar")
    F_ = find(DT, C, sim, d.get("scope", "all"))
    sort = d.get("sort") or ("sim" if sim else "score")
    dr = int(d.get("dir") or -1)
    if d.get("miss"):
        F_["ok"][:] = False
    o = order(sort, dr, F_)
    o = o[F_["ok"][o]]
    off = max(0, int(d.get("offset") or 0))
    lim = min(max(1, int(d.get("limit") or 40)), 1500)
    cols = [k for k in (d.get("cols") or []) if k in FD.F][:14]
    G_ = FD.ref(C)
    QC = {k: DT.pct(k, G_) for k in cols if k in DT.Q}

    def row(i):
        r = light(P[i])
        r["score"] = round(float(F_["score"][i]))
        r["v"] = {
            k: [
                FD.fmt(k, DT.V[k][i]),
                None if k not in QC or np.isnan(QC[k][i]) else round(float(QC[k][i])),
            ]
            for k in cols
        }
        r["pp"] = [
            FD.POS[k] for k, v in sorted(DT.pos[i].items(), key=lambda t: -t[1]) if v >= 0.12
        ][:3]
        r["sim"] = None if F_["dist"] is None else round(100 - float(F_["dist"][i]))
        return r

    must = [c for c in C if not c.get("nice")]
    inf = iter(F_["info"])
    return clean(
        dict(
            total=int(F_["ok"].sum()),
            sort=sort,
            dir=dr,
            conds=[
                {**c, "label": FD.label(c, DT), **(next(inf) if not c.get("nice") else {})}
                for c in C
            ],
            rows=[row(i) for i in o[off : off + lim]],
            ids=[P[i]["id"] for i in o[:600]],
            near=(
                [
                    dict(p=light(P[i]), cond=FD.label(c, DT), val=val(i, c))
                    for _, i, c in F_["near"][:8]
                ]
                if F_["ok"].sum() < 12
                else []
            ),
        )
    )


@app.get("/api/search")
def do_search(q: str = "", scope: str = "all", limit: int = 40):
    """skrot: zdanie -> wynik, uzywany na stronie Ekstraklasy"""
    r = parse(q[:400], DT)
    e = do_find(
        dict(
            conds=r["conds"],
            similar=r["similar"],
            scope=scope,
            limit=limit,
            miss=bool(r["words"] and not r["conds"] and not r["similar"] and not r["sort"]),
            sort=(r["sort"] or [None])[0],
            dir=(r["sort"] or [0, -1])[1],
        )
    )
    return {
        **e,
        "conds": [c["label"] for c in r["conds"]]
        + ([f"podobny stylem do: {BY[r['similar']]['name']}"] if r["similar"] else []),
        "words": r["words"],
        "nope": r["nope"],
        "psort": r["sort"],
    }


def dest(ids, c):
    D = CUR.loc[ids].copy()
    D["s_L"] = c["L"]
    D["dL"] = c["L"] - D.L
    D["d_ts"] = TS.get((c["lig"], c["id"]), -0.2)
    D["c_lv"] = c["lv"]
    D["s_team"] = c["id"]
    D["s_lig"] = c["lig"]
    return MM.compete(D, RIV)


RIV = MM.rivals(CUR)


def minutes(ids, c):
    """szansa na 30, 50 i 70% minut klubu po przejsciu do klubu c"""
    return MM.prob(MIN["m"], dest(ids, c))


_ok = lambda i: i in CUR.index and CUR.at[i, "mins"] >= 300 and CUR.at[i, "mv"] == CUR.at[i, "mv"]


def similar(p, n=8):
    z = sorted(
        ((dist(p, x), x) for x in P if x["id"] != p["id"] and x["g"] == p["g"] and x["st"]),
        key=lambda t: t[0],
    )[:n]
    return [
        dict(
            id=x["id"],
            name=x["name"],
            club=x["club"],
            league=x["league"],
            age=x["age"],
            value=x["value"],
            lvl=x["lvl"],
            photo=x["photo"],
            crest=x["crest"],
            d=round(d),
        )
        for d, x in z
        if d < 60
    ]


LAB = {
    "xg_non_penalty": "xG bez karnych",
    "xa": "xA",
    "total_shots": "Strzały",
    "goals": "Gole",
    "touches_in_opposition_box": "Kontakty w polu karnym",
    "chances_created": "Wykreowane szanse",
    "dribbles_succeeded": "Udane dryblingi",
    "passes_into_final_third": "Podania w tercję ataku",
    "passes_completed": "Celne podania",
    "crosses_completed": "Celne dośrodkowania",
    "tackles": "Odbiory",
    "interceptions": "Przechwyty",
    "recoveries": "Odzyskane piłki",
    "clearances": "Wybicia",
    "aerial_duels_won": "Wygrane w powietrzu",
    "was_fouled": "Wywalczone faule",
    "saves": "Interwencje",
    "goals_prevented": "Uratowane gole",
    "high_claims": "Wyłapane piłki górne",
    "pass_acc": "Celność podań",
    "longp": "Celność długich podań",
    "duel": "Skuteczność pojedynków",
    "aer": "Skuteczność w powietrzu",
    "drib": "Skuteczność dryblingu",
    "savep": "Skuteczność interwencji",
}
lata = lambda a: f"{int(a)} {'lata' if int(a)%10 in(2,3,4) and int(a)%100//10!=1 else 'lat'}"


def verdict(p):
    """za, ryzyka i pytania na mecz: tylko z danych, kazde z liczba"""
    z, r, q = [], [], []
    st = p["st"] or {}
    reach = p["ek"] or (
        p["value"] is not None and p["value"] <= 3e6 and (p.get("zas") is None or p["zas"] >= 10)
    )
    top = sorted(
        (
            (v[1], k)
            for k, v in st.items()
            if k not in ("clearances", "saves", "savep", "goals_prevented", "drib")
        ),
        reverse=True,
    )
    if p["lvl"] is not None and p["lvl"] >= 75:
        z.append(f"Poziom lepszy niż u {p['lvl']:.0f}% graczy na tej pozycji w Ekstraklasie")
    elif not p["ligpl"] and (p["own"] or 0) >= 75:
        z.append(f"W swojej lidze lepszy niż {min(p['own'],99):.0f}% graczy na pozycji")
    for v, k in top[:2]:
        if v >= 85:
            z.append(f"{LAB[k]}: lepiej niż {v}% ligi na tej pozycji")
    if p["age"] and p["age"] < 23 and (p["share"] or 0) >= 0.6:
        z.append(f"W wieku {int(p['age'])} lat gra {p['share']*100:.0f}% minut drużyny")
    if p["gap"] is not None and p["gap"] >= 0.2:
        z.append(f"Cena o {(1-1/(1+p['gap']))*100:.0f}% niższa, niż wynika z gry i wieku")
    if p["ppl"] is not None and p["ppl"] >= 0.65 and reach and not p.get("was"):
        z.append(f"Szansa na połowę minut w przeciętnym klubie Ekstraklasy: {p['ppl']*100:.0f}%")
    if p.get("was"):
        r.append(
            f"Zmienił klub. Statystyki pochodzą co najmniej częściowo z poprzedniego ({p['was']})"
        )
    if not p["ek"] and p.get("zas") is not None and p["zas"] < 10 and (p["value"] or 9e9) <= 3.4e6:
        r.append(
            "Mimo ceny raczej poza zasięgiem Ekstraklasy: tacy gracze zwykle trafiają do mocniejszych lig"
        )
    if p.get("loan"):
        r.append(
            f"Jest wypożyczony. Kartę ma {p['loan']}, więc rozmowy trzeba prowadzić też z tym klubem"
        )
    if p["mins"] < 900:
        r.append(f"Tylko {p['mins']} minut w ostatnim roku")
    ij = (EXT.get(p["id"]) or {}).get("inj")
    if ij and ij["d12"] >= 60:
        r.append(f"Przez urazy stracił {ij['d12']} dni w ostatnim roku")
    elif ij and ij["n"] >= 4:
        r.append(f"Częste urazy: od lipca 2023 co najmniej tygodniowych przerw było {ij['n']}")
    elif (p["inj"] or 0) >= 0.2:
        r.append(f"Uraz zgłoszono przy {p['inj']*100:.0f}% meczów z ostatniego roku")
    if (
        p["share"]
        and p["s120"] is not None
        and p["share"] >= 0.45
        and p["s120"] < p["share"] - 0.25
    ):
        r.append(
            f"Traci miejsce: {p['s120']*100:.0f}% minut w ostatnich 4 miesiącach wobec {p['share']*100:.0f}% w roku"
        )
    if (
        p["gap"] is not None and p["gap"] <= -0.25 and (p["age"] or 30) >= 22
    ):  # u mlodszych wysoka cena w testach nie zapowiadala spadku
        r.append(
            f"Rynek wycenia go wyżej, niż wynika z samej gry (model: {(p['fair'] or 0)/1e6:.1f} mln €)".replace(
                ".", ","
            )
        )
    if p["age"] and p["age"] >= 29 and reach:
        r.append(f"{lata(p['age'])}, więc odsprzedaż będzie trudna")
    if p["g"] == "GK":
        r.append("Ocena bramkarzy z danych jest mało wiarygodna, decyduje obserwacja")
    if not p["ligpl"] and LG.get(p["lig"], {}).get("L", 0) <= -0.25:
        r.append(f"Słabsza liga ({p['league']}), statystyki mogą nie przenieść się wprost")
    if p["contract"] and p["contract"] <= CZ.KONS and p["ek"]:
        z.append(f"Kontrakt kończy się najpóźniej w czerwcu {CZ.KON.year}")
    if p["inj"] is None and not ij and p["mins"] and reach:
        q_inj = True
    else:
        q_inj = False
    d = DT.D[DT.ix[p["id"]]]
    x = d.get("x") or {}
    pq = lambda k: (
        None if k not in DT.Q or np.isnan(DT.Q[k][DT.ix[p["id"]]]) else DT.Q[k][DT.ix[p["id"]]]
    )
    ps = DT.pos[DT.ix[p["id"]]]
    pn = [FD.POS[k] for k, v in sorted(ps.items(), key=lambda t: -t[1]) if v >= 0.15]
    Q = []
    if (x.get("over") or 0) >= 2.5:
        Q.append(
            (
                3,
                f"Strzelił o {x['over']:.1f} gola więcej, niż wynikało z sytuacji. Czy to wykończenie, czy seria?".replace(
                    ".", ",", 1
                ),
            )
        )
    if (x.get("over") or 0) <= -2.5:
        Q.append(
            (
                3,
                f"Strzelił o {-x['over']:.1f} gola mniej, niż wynikało z sytuacji. Skąd biorą się pudła?".replace(
                    ".", ",", 1
                ),
            )
        )
    if x.get("pk") and x.get("g12") and x["pk"] / x["g12"] >= 0.4:
        Q.append((3, f"{x['pk']:.0f} z {x['g12']:.0f} goli to karne. Jak groźny jest z gry?"))
    if (
        p["share"]
        and p["s120"] is not None
        and p["share"] >= 0.45
        and p["s120"] < p["share"] - 0.25
    ):
        Q.append((4, "Dlaczego gra mniej: uraz, rywal na pozycji czy decyzja trenera?"))
    if d.get("now"):
        Q.append(
            (
                4,
                "Ostatnio był poza kadrą meczową ("
                + {"injury": "uraz", "suspension": "zawieszenie"}.get(d["now"][0], "powołanie")
                + "). Kiedy wraca i w jakiej jest dyspozycji?",
            )
        )
    if (x.get("injm") or 0) >= 8:
        Q.append(
            (4, f"Opuścił {x['injm']:.0f} meczów przez urazy. Jakie to kontuzje i czy wracają?")
        )
    if len(pn) >= 3:
        Q.append((2, f"Grał jako {', '.join(pn[:3])}. Gdzie jest naprawdę najlepszy?"))
    if p["form"] is not None and p["form"] >= 1.9:
        Q.append((2, "Co zmieniło się w ostatnich 8 meczach: rola, ustawienie czy rywale?"))
    if p["mins"] < 900 and p["mins"]:
        Q.append((3, "Mała próba minut. Obejrzyj co najmniej trzy pełne mecze"))
    if q_inj:
        Q.append((2.6, "W tej lidze prawie nie ma zgłoszeń urazów. Zapytaj o historię zdrowotną"))
    T = {
        "GK": [
            ("passp", "Rozgrywanie pod naciskiem, bo celność podań ma niską"),
            ("claims", "Wyjścia do dośrodkowań, bo rzadko wyłapuje górne piłki"),
        ],
        "CB": [
            ("airp", "Pojedynki w powietrzu z silnym napastnikiem"),
            ("past", "Obrona jeden na jednego, bo rywale często go mijają"),
            ("passp", "Wyprowadzanie piłki pod naciskiem"),
            ("duel", "Twardość w pojedynkach"),
        ],
        "FB": [
            ("past", "Obrona jeden na jednego, bo rywale często go mijają"),
            ("cross", "Jakość dośrodkowań w pełnym biegu"),
            ("airp", "Obrona dalszego słupka przy dośrodkowaniach"),
            ("duel", "Twardość w pojedynkach"),
        ],
        "CM": [
            ("keep", "Gra pod naciskiem, bo często traci piłkę w stosunku do liczby kontaktów"),
            ("tack", "Czy pomaga w odbiorze, bo rzadko odbiera piłkę"),
            ("f3", "Czy gra do przodu, bo rzadko podaje w tercję ataku"),
            ("duel", "Twardość w pojedynkach"),
        ],
        "AM": [
            ("keep", "Decyzje przy piłce, bo często ją traci w stosunku do liczby kontaktów"),
            ("recov", "Praca po stracie, bo rzadko odzyskuje piłkę"),
            ("chances", "Ostatnie podanie, bo tworzy mało szans"),
            ("xg", "Wejścia w pole karne, bo ma mało sytuacji"),
        ],
        "ST": [
            ("airp", "Gra głową i utrzymanie długiej piłki"),
            ("box", "Ruch w polu karnym, bo rzadko ma tam piłkę"),
            ("passes", "Udział w rozegraniu, bo rzadko podaje"),
            ("duel", "Gra ze stoperem na plecach"),
        ],
    }
    for v, t in sorted((pq(k), t) for k, t in T[p["g"]] if pq(k) is not None and pq(k) <= 30)[:2]:
        Q.append((3.5 - v / 100, t))
    if len(Q) < 2:
        Q += [
            (
                1,
                {
                    "GK": "Ustawienie i komunikacja z obroną",
                    "CB": "Ustawienie, gdy drużyna gra wysoko",
                    "FB": "Zabezpieczenie przestrzeni za plecami",
                    "CM": "Orientacja przed przyjęciem piłki",
                    "AM": "Zachowanie bez piłki w obronie",
                    "ST": "Ruch bez piłki na granicy spalonego",
                }[p["g"]],
            )
        ]
    q = [t for _, t in sorted(Q, key=lambda t: -t[0])]
    return dict(za=z[:5], ryzyka=r[:5], pytania=q[:3])


def bio(k, p):
    """karta zawodnika: kariera z herbami klubow i sumy z seniorskiej pilki"""
    b = dict(BIO.get(k) or {})
    c = b.get("kar") or []
    b["kar"] = [
        dict(n=n, crest=pic("clubs", t) if t and t > 0 else None, od=o, do=d, m=m, g=g, wyp=w)
        for n, t, o, d, m, g, w in c
    ]
    b["razem"] = dict(
        m=sum(x[4] or 0 for x in c),
        g=sum(x[5] or 0 for x in c),
        k=len({x[0] for x in c if not re.search(r"\b(II|B|U\d+|Reserves|Youth|Res\.?)$", x[0])}),
    )
    w = next((x for x in c if x[1] != p["team"] and x[2] and (x[4] or 0) > 0), None)
    b["przed"] = w and w[0]
    return b


def po(p):
    """ile z poziomu zza granicy zostawalo zwykle po przejsciu do nowej ligi (z dawnych transferow)"""
    a, b = REP["minutes"]["skala"]["po"]
    return None if p["ek"] or p["mk"] is None or p["g"] == "GK" else round(a + b * p["mk"])


def fee(p):
    """[dol, srodek, gora] spodziewanej kwoty: wyceny FotMob i Transfermarkt razem oraz wiek (engine/m_fee.py)"""
    f = (FEE.get(str(p["id"])) or {}).get("f")
    return f or ([p["value"] * x for x in (0.55, 0.85, 1.4)] if p["value"] else None)


@app.get("/api/players/{pid}")
def player(pid: int):
    if pid not in BY:
        raise HTTPException(404, "Nie ma takiego zawodnika")
    p = dict(BY[pid])
    k = str(pid)
    _n = KAD["nr"].get(k)
    _x = EXT.get(pid) or {}
    p["cup"] = _x.get("cup")
    p["injc"] = _x.get("inj")
    p["injh"] = _x.get("ih", [])
    p["number"] = _n[1] if _n and _n[0] == p["team"] else None
    p["pitch"] = POSM.get(pid, [])
    p["shots"] = SHOT.get(pid, [])
    p["form8"] = KAD["mecze"].get(k, [])
    p["seasons"] = SEAS.get(k, [])
    p["values"] = VALS.get(k, [])
    p["moves"] = [m for m in MOVES.get(k, []) if m[0] > "2015"][-8:]
    cs = CASES.get(k)
    p["cases"] = cs and {
        **cs,
        "top": [[*t[:10], pic("players", t[9]), t[9] in BY] for t in cs["top"]],
    }
    p["similar"] = similar(p) if p["st"] else []
    p["verdict"] = verdict(p) if p["mins"] >= 300 else None
    p["L"] = LG.get(p["lig"], {}).get("L")
    p["bio"] = bio(k, p)
    p["mkt"] = _m(p)
    p["po"] = po(p)
    _d = DT.D[DT.ix[pid]].get("x") or {}
    p["phys"] = [_d.get(z) for z in ("speed", "spr", "km")] if _d.get("speed") else None
    p["last"] = {z: _d.get(z) for z in ("g12", "a12", "xg12", "injd")}
    p["move"] = bool(_ok(pid) and p["mins"] >= 450)
    if p["move"]:
        p["dst"] = default_league(p)
    p["labels"] = {k: LAB[k] for k in (p["st"] or {})}
    p["fee"] = fee(p)
    p["fee_n"] = REP["fee"]["n_uczenie"] + REP["fee"]["n_test"]
    p["tmv"] = (FEE.get(k) or {}).get("tm")
    return clean(p)


@app.get("/api/clubs")
def clubs():
    return [
        dict(
            id=c["id"],
            name=c["name"],
            lig=c["lig"],
            league=c["league"],
            L=c["L"],
            crest=pic("clubs", c["id"]),
        )
        for c in CLUBS
    ]


def default_league(p):
    """dla gracza z zagranicy Ekstraklasa; dla naszego liga silniejsza od Ekstraklasy, w ktorej typowy zakup kosztuje tyle co on"""
    if not p["ek"]:
        return 196
    z = [
        (abs(math.log((p["value"] or 5e5) / np.median(v))), l)
        for l, v in BUY.items()
        if l != 196 and l in LG and LG[l]["L"] >= 0.05 and len(v) >= 25
    ]
    return min(z)[1]


def level_in(pid, l):
    """miejsce wsrod obecnych graczy ligi l na tej samej pozycji, po przeliczeniu oceny na te lige"""
    r = CUR.loc[pid]
    if r.pg == "GK":
        return None
    q = CUR[(CUR.lig == l) & (CUR.pg == r.pg) & (CUR.mins >= 450)]
    q = q[q.player_id != pid]
    if len(q) < 8:
        return None
    if l == r.lig:
        z, sd = r.lvl, r.lsd
    else:
        z, sd = (
            float(
                EN["mz"].predict(
                    tX(pd.DataFrame([r]).assign(dL=LG[l]["L"] - r.L, d_ts=0.0).infer_objects())
                )[0]
            ),
            REP["minutes"]["sd"],
        )
    P_ = lambda v: float(np.clip(NORM.cdf((v - q.lvl.values) / q.lsd.values).mean() * 100, 1, 99))
    return dict(p=P_(z), lo=P_(z - 1.28 * sd), hi=P_(z + 1.28 * sd), n=len(q))


def price_in(p, l):
    """cena na tle graczy, ktorzy w ostatnich 2 latach naprawde weszli do ligi l"""
    v = BUY.get(l)
    if v is None or len(v) < 25 or not p["value"]:
        return None
    lo, md, hi = np.quantile(v, [0.1, 0.5, 0.9])
    return dict(
        pct=float((v < p["value"]).mean() * 100),
        lo=float(lo),
        md=float(md),
        hi=float(hi),
        n=len(v),
        zone="over" if p["value"] > hi else "under" if p["value"] < lo else "in",
    )


@app.get("/api/move/{pid}")
def move(pid: int, league: int):
    if not (pid in BY and _ok(pid) and CUR.at[pid, "mins"] >= 450) or league not in LG:
        raise HTTPException(404, "Za mało danych")
    p = BY[pid]
    return clean(
        dict(
            gk=p["g"] == "GK",
            league=EB.LEAGUE[league],
            lig=league,
            L=LG[league]["L"],
            own=league == int(CUR.at[pid, "lig"]),
            level=level_in(pid, league),
            price=price_in(p, league),
        )
    )


FACT = {
    "Cena wobec klubu i rywali": ["rel", "relp", "ahead", "lmv"],
    "Różnica poziomu drużyn i lig": ["dabs", "L", "ts"],
    "Gra": ["lvl", "z365"] + MM.PRO,
    "Minuty, gdy był w kadrze": ["in365", "in120", "share"],
    "Urazy i nieobecności": ["inj", "sq365", "sq120"],
    "Wiek": ["age", "y20", "old"],
}


@app.get("/api/simulate")
def simulate(player: int, club: int):
    if not _ok(player) or club not in CB:
        raise HTTPException(404, "Za mało danych do symulacji")
    c = CB[club]
    p = BY[player]
    D = dest([player], c)
    X = MM.fX(D)
    pr = MM.prob(MIN["m"], D)[0]
    m = MIN["m"][0.5][0]
    w = pd.Series((m[:-1].transform(X) * m[-1].coef_)[0], index=X.columns)
    x = X.iloc[0]
    q = (
        CUR[
            (CUR.team_id == club)
            & (CUR.pg == p["g"])
            & (CUR.m120 >= 90)
            & (CUR.player_id != player)
        ]
        .sort_values("mv", ascending=False)
        .head(MM.SLOT[p["g"]] + 2)
    )
    n = MM.SLOT[p["g"]]
    a = MIN["past"]
    a = a[a.pg == p["g"]]
    near = dict(n=0)
    if x[["rel", "dabs", "in120", "age"]].notna().all():
        d = (
            ((a.rel - x.rel) / 0.6) ** 2
            + ((a.dabs - x.dabs) / 0.5) ** 2
            + ((a.in120 - x.in120) / 0.3) ** 2
            + ((a.age - x.age) / 2.5) ** 2
        )
        z = a.assign(d=d)[d <= 2.2].sort_values("d").head(80)
        near = dict(n=len(z), obs=float((z.sh >= 0.5).mean()) if len(z) else None)
    W = []
    lo, hi = REP["minutes"]["zakres"]["rel"]
    if x.rel == x.rel and not lo <= x.rel <= hi:
        W.append(
            "Prawie nie było transferów graczy tak "
            + ("drogich" if x.rel > hi else "tanich")
            + " na tle klubu, więc to tylko przybliżenie."
        )
    elif near["n"] < 25:
        W.append("Podobnych transferów było niewiele, więc traktuj wynik ostrożnie.")
    if D.sq120.iloc[0] < 0.4:
        W.append(
            f"W ostatnich 4 miesiącach był w kadrze tylko w {D.sq120.iloc[0]*100:.0f}% meczów. Model nie liczy tego jak ławki, ale nie zna przyczyny."
        )
    if p["mins"] < 900:
        W.append("Ma mało minut, więc ocena jego gry jest niepewna.")
    return clean(
        dict(
            p=[float(v) for v in pr],
            base=[REP["minutes"]["base"][k] for k in ("30", "50", "70")],
            club=c["name"],
            league=c["league"],
            lig=c["lig"],
            near=near,
            warn=W,
            slot=n,
            rivals=[
                dict(
                    id=int(i),
                    name=(
                        BY[i]["name"]
                        if i in BY
                        else r.sname if isinstance(r.sname, str) else r["name"]
                    ),
                    value=float(r.mv) if r.mv == r.mv else None,
                    share=float(r.share120) if r.share120 == r.share120 else None,
                    link=i in BY,
                )
                for i, r in q.iterrows()
            ],
            factors=sorted(
                [dict(name=k, effect=float(w[v].sum())) for k, v in FACT.items()],
                key=lambda f: -abs(f["effect"]),
            ),
        )
    )


EKC = sorted({p["team"] for p in P if p["ek"] and p["team"]})
for (
    _t
) in (
    EKC
):  # beniaminek przed pierwszym meczem w lidze: sila z wartosci kadry nieznana, wiec jak slabszy klub ligi
    if _t not in CB:
        CB[_t] = dict(
            id=_t,
            name=next(p["club"] for p in P if p["team"] == _t and p["ek"]),
            lig=196,
            league=EB.LEAGUE[196],
            L=LG[196]["L"],
            lv=float(LM[196] - 0.2),
        )
        CLUBS.append(CB[_t])
        TN.setdefault(_t, CB[_t]["name"])
        TL.setdefault(_t, 196)
FLOW = REP["market"]["skad"]["lig"]
FLOWN = REP["market"]["skad"]["n"]
SLOT = {"GK": 1, "CB": 2, "FB": 2, "CM": 3, "AM": 2, "ST": 1}
GN = {
    "GK": "Bramkarze",
    "CB": "Środkowi obrońcy",
    "FB": "Boczni obrońcy i wahadłowi",
    "CM": "Środkowi pomocnicy",
    "AM": "Skrzydłowi i ofensywni",
    "ST": "Napastnicy",
}


def line(t, g):
    s = sorted(
        [p for p in P if p["ek"] and p["team"] == t and p["g"] == g],
        key=lambda p: -(p["s120"] or 0) * 100 - (p["share"] or 0) * 20 - p["mins"] / 1e4,
    )
    n = SLOT[g]
    core = s[:n]
    lv = [p["lvl"] if p["lvl"] is not None else 50 if g == "GK" else 25 for p in core] or [0]
    return s, core, float(np.mean(lv))


_Q = {g: sorted(line(t, g)[2] for t in EKC) for g in GN}


def _needs():
    """szansa, ze klub za rok ma na pozycji nowego gracza w skladzie; model z 26 lig"""
    i = [p["id"] for p in P if p["ek"] and p["id"] in CUR.index and p["team"]]
    s = CUR.loc[i].reset_index(drop=True)
    s["team_id"] = [BY[k]["team"] for k in i]
    s["pg"] = [BY[k]["g"] for k in i]
    s["lig"] = 196
    d = nrows(s)
    d["p"] = NE["m"].predict_proba(nX(d))[:, 1]
    return {
        (int(a), b): (float(c), float(e), float(h))
        for a, b, c, e, h in zip(d.team, d.g, d.p, d.zr, d.sh)
    }


NP = _needs()


def needs(t):
    out = []
    for g in GN:
        s, core, q = line(t, g)
        p_, zr, sh = NP.get((t, g), (NE["base"][g], 0.5, 0.5))
        b = NE["base"][g]
        deep = [p for p in s if p["mins"] >= 700]
        ex = [p for p in core if p["contract"] and p["contract"] <= CZ.KONS]
        old = [p for p in core if p["age"] and p["age"] >= 31]
        go = [p for p in core if (p["up"] or 0) >= 0.25]
        why = []
        if sh < 0.55:
            why.append(
                f"nikt nie ma pewnego miejsca: podstawowi zagrali {sh*100:.0f}% minut z ostatnich 4 miesięcy"
            )
        if zr <= 0.3 and g != "GK":
            why.append(f"oceny niższe niż w {(1-zr)*100:.0f}% klubów ligi")
        if ex:
            why.append("kończą się kontrakty: " + ", ".join(p["name"] for p in ex))
        if old:
            why.append("wiek 31+: " + ", ".join(p["name"] for p in old))
        if len(deep) < SLOT[g] + (0 if g == "GK" else 1):
            why.append(f"płytka obsada: {len(deep)} z regularną grą")
        if go:
            why.append("możliwe odejście w górę: " + ", ".join(p["name"] for p in go))
        d_ = p_ - b
        u = p_ / b + 0.35 * len(ex) / SLOT[g]
        urg = (
            2
            if d_ >= 0.06 or (len(ex) >= max(1, SLOT[g] - 1) and d_ > -0.05)
            else 1 if d_ >= 0 or ex else 0
        )
        out.append(
            dict(
                urg=urg,
                zr=None if g == "GK" else round(zr * 100),
                pts=round(u, 2),
                g=g,
                name=GN[g],
                score=round(p_ * 100),
                base=round(b * 100),
                need=urg == 2,
                pri=u,
                quality=round(q),
                why=why,
                players=[dict(**light(p), core=p in core) for p in s],
            )
        )
    return sorted(out, key=lambda x: -x["pri"])


_t = pd.read_parquet(DATA / "engine/transfers.parquet")
_t["date"] = pd.to_datetime(_t.date).dt.tz_localize(None)
_t = _t[(_t.date >= CZ.TRZY) & (_t.fee > 0)].sort_values("fee", ascending=False)


def budget(t, mv):
    """do tylu klub zwykle placi: trzy czwarte znanych zakupow; gdy znamy mniej niz trzy kwoty, szacunek z wartosci kadry"""
    x = _t[_t.to_id == t]
    if len(x) >= 3:
        return dict(
            cap=max(round(float(x.fee.quantile(0.75)) / 1e5) / 10, 0.1),
            src="fee",
            top=float(x.fee.iloc[0]),
            who=x["name"].iloc[0],
            year=int(x.date.iloc[0].year),
            n=len(x),
            med=float(x.fee.median()),
        )
    return dict(cap=round(max(np.quantile(mv, 0.85), 4e5) / 1e5) / 10, src="est", n=len(x))


@app.get("/api/club/{t}")
def club(t: int):
    if t not in EKC:
        raise HTTPException(404, "Nie ma takiego klubu")
    s = [p for p in P if p["ek"] and p["team"] == t]
    w = [p["mins"] for p in s]
    mv = sorted([p["value"] for p in s if p["value"]], reverse=True)
    return dict(
        id=t,
        name=s[0]["club"],
        crest=pic("clubs", t),
        n=len(s),
        value=sum(mv),
        age=float(np.average([p["age"] for p in s], weights=np.array(w) + 1)),
        strength=TS.get((196, t)),
        budget=budget(t, mv),
        cap=budget(t, mv)["cap"],
        needs=needs(t),
        style=STYLE["styl"].get(str(t)),
        buys=STYLE["zakupy"].get(str(t)),
        vrank=int(sum(v > sum(mv) for v in SQV.values())) + 1,
        nclub=len(SQV),
    )


# skad klub bierze graczy: wlasna historia klubu dopelniona srednia ligi
_f = pd.read_parquet(
    DATA / "engine/transfers.parquet", columns=["date", "from_id", "to_id", "loan"]
)
_f["date"] = pd.to_datetime(_f.date).dt.tz_localize(None)
_f = _f[(_f.date >= CZ.TRZY) & _f.to_id.isin(EKC) & ~_f.from_id.isin(EKC)]
_f["l"] = _f.from_id.map(TL)
_f = _f[_f.l.notna()]
FSH = _f.l.value_counts(normalize=True).to_dict()
FCL = {int(k): g.l.value_counts().to_dict() for k, g in _f.groupby("to_id")}


def flow(t, l):
    c = FCL.get(t, {})
    n = sum(c.values())
    return (c.get(l, 0) + 8 * FSH.get(l, 0)) / (n + 8)


def weak_side(t, g):
    """strona boiska, na ktorej klub ma slabsza obsade: (strona, roznica poziomu)"""
    if g not in ("FB", "AM"):
        return None
    q = {}
    for d in ("L", "P"):
        v = sorted(
            [
                p["lvl"] if p["lvl"] is not None else 25
                for p in P
                if p["ek"]
                and p["team"] == t
                and p["g"] == g
                and p["side"] == d
                and p["mins"] >= 300
            ],
            reverse=True,
        )
        q[d] = v[0] if v else 0
    d = min(q, key=q.get)
    return (d, q["L" if d == "P" else "P"] - q[d]) if abs(q["L"] - q["P"]) >= 15 else None


@app.get("/api/targets/{t}")
def targets(
    t: int,
    g: str,
    vmax: float = 0,
    amax: float = 0,
    role: str = "",
    scope: str = "abroad",
    plan: str = "now",
    deal: str = "all",
    style: str = "",
    limit: int = 20,
):
    """Ranking sklada sie z rzeczy sprawdzonych na dawnych transferach: poziom, szansa na minuty w TYM klubie, cena typowa dla TEGO klubu i ligi, z ktorych kupuje.
    Podobienstwo stylu do klubu nie wchodzi: na 8494 transferach nie mialo zwiazku ani z minutami, ani z ocena.
    """
    if t not in EKC or g not in GN:
        raise HTTPException(404, "Nieznany klub lub pozycja")
    if not vmax:
        vmax = club(t)["cap"]
    c = CB[t]
    gk = g == "GK"
    base = None if gk else line(t, g)[2]
    pool = [
        p
        for p in P
        if p["g"] == g
        and p["team"] != t
        and p["value"]
        and (
            fee(p)[1] <= vmax * 1e6
            and deal != "free"
            or AD.free(p)
            and deal != "buy"
            and p["value"] <= 2 * vmax * 1e6
        )
        and not (deal == "buy" and AD.free(p))
        and p["mins"] >= 700
        and not p.get("was")
        and _ok(p["id"])
        and (not amax or p["age"] < amax + 1)
        and (p["ek"] if scope == "ek" else not p["ek"] if scope == "abroad" else True)
        and (gk or p["lvl"] is not None or p["mk"] is not None)
        and (not role or (p["roles"] or {}).get(role, 0) >= 65)
    ]
    if not pool:
        return dict(rows=[], total=0, cap=vmax, base=base, flown=FLOWN)
    pr = minutes([p["id"] for p in pool], c)[:, 1]
    val = np.array([p["value"] for p in pool], float)
    ws = weak_side(t, g)
    lv = np.array(
        [
            50.0 if gk else p["mk"] if p["mk"] is not None else 50 + (p["lvl"] - 50) * 0.6
            for p in pool
        ]
    )
    own = np.array([50.0 if gk else p["own"] or 0.0 for p in pool])
    price = np.exp(-0.5 * ((np.log(val) - c["lv"]) / 0.9) ** 2)
    fl = np.array([1.0 if p["ek"] else flow(t, p["lig"]) for p in pool])
    fl = np.minimum(fl / max(max(FSH.values()), 1e-9), 1)
    gr = np.clip([p["q"][2] if p["q"] else -0.2 for p in pool], -0.5, 1.0)
    age = np.array([p["age"] or 27 for p in pool])
    side = np.array([bool(ws) and p["side"] == ws[0] for p in pool])
    W = (
        dict(lv=0.20, own=0.18, pr=0.26, price=0.20, fl=0.12, gr=0.04)
        if plan == "now"
        else dict(lv=0.14, own=0.16, pr=0.14, price=0.08, fl=0.10, gr=0.30)
    )
    wg = AD.weights(style, STYLE["styl"].get(str(t)))
    ft = [
        AD.fit(p, wg) if wg else None for p in pool
    ]  # styl to swiadomy wybor uzytkownika, domyslnie wylaczony
    zs = np.array([100.0 if p["ek"] or p["zas"] is None else p["zas"] for p in pool])
    rich = np.array([richer(p, c) for p in pool])
    fre = np.array(
        [AD.free(p) for p in pool]
    )  # rich: ile razy drozsza kadra niz w klubie kupujacym
    core = line(t, g)[1]
    bt = beats(pool, core)
    up_ = np.array([0.5 if b is None else b for b in bt])  # ile wnosi w TYM klubie, a nie ogolnie
    s = (
        0.12 * np.array(AD.lack(pool, core))
        + 0.30 * (up_ - 0.5)
        - 0.12 * (up_ < 0.4)
        + W["lv"] * lv / 100
        + W["own"] * own / 100
        + W["pr"] * pr
        + W["price"] * price
        + W["fl"] * fl
        + W["gr"] * gr
        + 0.07 * side
        + 0.03 * fre
        - 0.05 * (rich > RICH[0])
        - 0.07 * (rich > RICH[1])
        - 0.30 * (zs < 10)
        - 0.10 * ((zs >= 10) & (zs < 20))
        + 0.22 * np.array([0.0 if f is None else (f - 50) / 50 for f in ft])
        - 0.10 * np.maximum(0, age - 30) / 3
        - (0 if plan == "now" else 0.02 * np.maximum(0, age - 24))
        - np.array([0.06 if (p["up"] or 0) >= 0.3 else 0 for p in pool])
    )
    o = np.argsort(-s)[:limit]
    btt = bt

    def row(n, i):
        p = pool[i]
        v = verdict(p)
        fe = fee(p)
        za = [z for z in v["za"] if not z.startswith(("Szansa na", "Kontrakt"))]
        return dict(
            **light(p),
            pc=float(pr[i]),
            free=bool(fre[i]),
            flow=None if p["ek"] else FLOW.get(p["league"], 0),
            score=round(float(s[i] * 100)),
            fee=fe,
            case=AD.case(
                p,
                c["name"],
                core,
                btt[i],
                float(pr[i]),
                ws,
                AD.precedents(p, ARR),
                float(rich[i]) if rich[i] > RICH[0] else None,
                fe,
                za,
                v["ryzyka"],
                plan,
                ft[i],
                wg,
                _card(p),
                po(p),
            ),
        )

    return clean(
        dict(
            total=len(pool),
            nfree=int(fre.sum()),
            cap=vmax,
            style=[AD.STY[k][0] for k in wg],
            noted=bool(style) and not wg,
            base=base,
            flown=FLOWN,
            side=ws and dict(side=ws[0], gap=round(ws[1])),
            rows=[row(n, i) for n, i in enumerate(o)],
        )
    )


def beats(ps, core):
    """szansa, ze gracz bedzie w Ekstraklasie ocenial sie wyzej niz ten, ktorego mialby zastapic; z niepewnoscia obu ocen i przeliczenia ligi"""
    K_ = REP["minutes"]["lepszy"]
    out = [None] * len(ps)
    z = {}  # przelicznik z dawnych transferow: surowe prawdopodobienstwa byly zbyt pewne siebie
    if not ps or ps[0]["g"] == "GK" or not core:
        return out
    q = CUR.loc[[p["id"] for p in ps if p["id"] in CUR.index]]
    z.update(q.lvl[q.lig == 196].to_dict())
    f = q[q.lig != 196]
    if len(f):
        z.update(zip(f.index, EN["mz"].predict(tX(f.assign(dL=-f.L, d_ts=0.0)))))
    for n, p in enumerate(ps):
        r = AD.replace(p, core)
        a = z.get(p["id"])
        if (
            a is None
            or a != a
            or r["id"] not in CUR.index
            or CUR.at[r["id"], "mins"] < 450
            or CUR.at[r["id"], "lvl"] != CUR.at[r["id"], "lvl"]
        ):
            continue
        v = min(
            max(
                float(
                    NORM.cdf(
                        (a - CUR.at[r["id"], "lvl"]) / math.hypot(REP["minutes"]["sd"], K_["lsd"])
                    )
                ),
                0.005,
            ),
            0.995,
        )
        out[n] = 1 / (1 + math.exp(-(K_["kos"] * math.log(v / (1 - v)) + K_["stala"])))
    return out


# kto naprawde przychodzil do Ekstraklasy: przyklady i to, o ile bogatsze kluby dawaly nam graczy
ARR = pd.read_parquet(DATA / "engine/arrivals.parquet")
ARR = (
    ARR[(ARR.s_lig == 196) & ARR.ext & ARR.mv.notna()]
    .sort_values("t")
    .drop_duplicates(["player_id", "s_team"], keep="last")
)
ARR["nm"] = [
    BY[i]["name"] if i in BY else a if isinstance(a, str) else b
    for i, a, b in zip(ARR.player_id, ARR.sname, ARR["name"])
]
ARR["kl"] = ARR.s_team.map(_all)
_lv = lambda l, t: TM.get((l, t))
_r = [
    math.exp(a - b)
    for a, b in ((_lv(x, y), _lv(196, z)) for x, y, z in zip(ARR.lig, ARR.team_id, ARR.s_team))
    if a is not None and b is not None and a == a and b == b
]
RICH = np.quantile(_r, [0.75, 0.9])


def richer(p, c):
    a = TM.get((p["lig"], p["team"]))
    return math.exp(a - c["lv"]) if a is not None and a == a else 1.0


def gkd(a, b):
    """bramkarze maja mniej wspolnych statystyk niz gracze z pola"""
    k = [x for x in (a["st"] or {}) if x in (b["st"] or {})]
    return (
        999
        if len(k) < 5
        else math.sqrt(sum((a["st"][x][1] - b["st"][x][1]) ** 2 for x in k) / len(k))
    )


@app.get("/api/suggest/{pid}")
def suggest(pid: int, skip: str = ""):
    """kogo zestawic z tym graczem i dlaczego"""
    if pid not in BY:
        raise HTTPException(404, "Nie ma takiego zawodnika")
    k = {int(v) for v in skip.split(",") if v.strip().isdigit()}
    lev = lambda p: _m(p)
    return clean(
        [
            dict(**r, p=light(BY[r["id"]]))
            for r in AD.suggest(BY[pid], P, dist if BY[pid]["g"] != "GK" else gkd, lev, k)
        ]
    )


FACTS = J("facts.json")
for _f_ in FACTS["facts"].values():
    if _f_["kind"] == "people":
        for _r_ in _f_["d"]:
            _p_ = BY[_r_[0]]
            _r_.append(light(_p_))
    if _f_["kind"] == "deals":
        for _r_ in _f_["d"]:
            _r_.append([pic("players", _r_[1]), _r_[1] in BY])
RANK = J("liga.json")


@app.get("/api/leagues")
def leagues():
    return RANK


@app.get("/api/facts")
def facts():
    return clean(FACTS)


STYLE = J("style.json")
SQV = {t: sum(p["value"] or 0 for p in P if p["ek"] and p["team"] == t) for t in EKC}


def _card(p):
    q = DT.Q.get("card")
    v = None if q is None else q[DT.ix[p["id"]]]
    return None if v is None or v != v else float(v)


ABR = J("abroad.json")
for _p in ABR["ex"] + ABR["pl"]:
    _p["photo"] = pic("players", _p["id"])
    _p["crest"] = pic("clubs", _p["team"])
    _p["league"] = EB.LEAGUE.get(_p["lig"])
    _p["zas"] = ZAS.get(str(_p["id"]))


@app.get("/api/abroad")
def abroad():
    return clean(ABR)


@app.get("/api/research")
def research():
    e = pd.read_parquet(DATA / "engine/leagues.parquet")
    return dict(
        market=REP["market"],
        level=REP["level"],
        strength=REP["strength"],
        over=REP["rating"],
        minutes=REP["minutes"],
        reach=REP["reach"],
        fee=REP["fee"],
        needs=NREP,
        style={
            k: STYLE[k] for k in ("nazwy", "stal", "gracz", "n_ruch", "n_pl", "kartki", "n_kartki")
        },
        leagues=[
            dict(
                id=int(r.id),
                name=r.liga,
                L=round(float(r.L), 2),
                games=None if r.mecze != r.mecze else int(r.mecze),
            )
            for r in e.sort_values("L", ascending=False).itertuples()
        ],
        n=len(P),
        upb=UPB,
        outb=OUTB,
    )


@app.get("/api/notes")
def notes():
    return json.load(open(NOTES)) if NOTES.is_file() else {}


@app.post("/api/notes/{pid}")
def note(pid: int, d: dict = Body(...)):
    if pid not in BY:
        raise HTTPException(404, "Nie ma takiego zawodnika")
    n = notes()
    v = {k: str(d.get(k, ""))[:4000] for k in ("status", "text", "grade") if d.get(k)}
    if v:
        n[str(pid)] = {**v, "at": str(pd.Timestamp.now())[:16]}
    else:
        n.pop(str(pid), None)
    json.dump(n, open(NOTES, "w"), ensure_ascii=False, indent=1)
    return n


app.mount("/photos", StaticFiles(directory=PH, check_dir=False))
app.mount("/images", StaticFiles(directory=IMG, check_dir=False))
app.mount("/", StaticFiles(directory=ROOT / "scout/web", html=True))
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=int(__import__("os").environ.get("SCOUT_PORT", 8765)),
        log_level="warning",
    )
