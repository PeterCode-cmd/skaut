"""Wymyslona liga do demo:  python -m demo.generuj   (ok. 2 minuty, wynik w demo/data)

To symulacja, a nie przerobione prawdziwe dane. Kazdy gracz ma ukryta klase, wiek i styl. Dwa razy w roku kluby kupuja i sprzedaja, a mecz to lista strzalow,
z ktorych czesc wpada. Silnik widzi tylko to, co widzialby w prawdziwych danych: wystepy, statystyki, wyceny i transfery.
Wszystkie kluby, gracze i wyniki sa zmyslone. Parametry (np. 12 strzalow na mecz) wpisano recznie. Ten sam seed daje zawsze te same dane.
"""

import gzip, json, pathlib, shutil, sys, time
import numpy as np, pandas as pd
from .nazwy import *

KAT = pathlib.Path(__file__).resolve().parent / "data"
R = np.random.default_rng(2027)
START, KONIEC = 2020, pd.Timestamp("2026-12-20")
STATY = 2022
# id ligi (jak w engine/base.py): nazwa, poziom w golach wzgledem ligi glownej, liczba klubow, kraj, kod w zbiorze Transfermarkt
LIGI = {
    47: ("Liga Królewska", 1.9, 16, "England", "GB1"),
    87: ("Liga Słoneczna", 1.6, 16, "Spain", "ES1"),
    48: ("Liga Wyspiarska", 0.9, 16, "Scotland", None),
    146: ("Liga Reńska", 0.8, 16, "Germany", None),
    57: ("Liga Tulipanowa", 0.6, 16, "Netherlands", "NL1"),
    46: ("Liga Bałtycka", 0.2, 16, "Denmark", "DK1"),
    69: ("Liga Alpejska", 0.1, 16, "Switzerland", "C1"),
    122: ("Liga Szumawska", 0.05, 16, "Czech Republic", "TS1"),
    196: ("Ekstraklasa", 0.0, 18, "Poland", None),
    38: ("Liga Naddunajska", -0.05, 16, "Austria", "A1"),
    189: ("Liga Karpacka", -0.35, 16, "Romania", "RO1"),
    182: ("Liga Bałkańska", -0.6, 16, "Serbia", "SER1"),
}
POZ = ["GK", "RB", "LB", "CB", "DM", "CM", "AM", "RW", "LW", "ST"]
GR = dict(GK=0, CB=1, RB=2, LB=2, DM=3, CM=3, AM=4, RW=4, LW=4, ST=5)
SZAB = [3, 2, 2, 5, 3, 3, 2, 2, 2, 3]  # 27 miejsc w kadrze
JEDEN = [
    ("GK", 11),
    ("RB", 32),
    ("CB", 34),
    ("CB", 36),
    ("LB", 38),
    ("DM", 64),
    ("CM", 66),
    ("RW", 83),
    ("AM", 85),
    ("LW", 87),
    ("ST", 105),
]
FMP = dict(
    GK="Keeper",
    RB="Right Back",
    LB="Left Back",
    CB="Center Back",
    DM="Defensive Midfielder",
    CM="Central Midfielder",
    AM="Attacking Midfielder",
    RW="Right Winger",
    LW="Left Winger",
    ST="Striker",
)
TMP = dict(
    GK="Goalkeeper",
    RB="Right-Back",
    LB="Left-Back",
    CB="Centre-Back",
    DM="Defensive Midfield",
    CM="Central Midfield",
    AM="Attacking Midfield",
    RW="Right Winger",
    LW="Left Winger",
    ST="Centre-Forward",
)
# srednie na 90 minut: bramkarz, stoper, boczny, srodkowy pomocnik, ofensywny, napastnik
ST_ = dict(
    passes_completed_total=(28, 55, 42, 50, 32, 20),
    long_balls_completed_total=(14, 6, 4, 4, 1.5, 1),
    crosses_completed_total=(0, 0.1, 2.8, 1, 3, 0.4),
    passes_into_final_third=(3, 5, 5, 6, 3, 1),
    tackles=(0.05, 1.5, 2, 1.9, 1.2, 0.5),
    interceptions=(0.05, 1.4, 1.2, 1.1, 0.5, 0.2),
    recoveries=(7, 5.5, 5, 6, 4, 2),
    clearances=(0.8, 4.5, 2.3, 1.2, 0.5, 0.7),
    blocks=(0, 0.8, 0.5, 0.4, 0.2, 0.1),
    aerial_duels_won_total=(0.5, 4.5, 2.4, 2.2, 2, 6),
    ground_duels_won_total=(0.3, 4.5, 7, 7.5, 10, 8),
    dribbles_succeeded_total=(0.02, 0.2, 1.2, 1.1, 3, 1.5),
    dispossessed=(0.01, 0.2, 0.5, 0.8, 1.4, 1.3),
    dribbled_past=(0.01, 0.5, 0.9, 0.9, 0.5, 0.2),
    was_fouled=(0.1, 0.7, 1.1, 1.3, 1.6, 1.4),
    fouls_committed=(0.05, 1, 1.1, 1.5, 1.2, 1.3),
    touches_in_opposition_box=(0, 1.2, 1.4, 1.4, 4, 5.5),
    key=(0.02, 0.3, 0.9, 1, 1.5, 0.8),
    high_claims=(0.6, 0, 0, 0, 0, 0),
    acted_as_sweeper=(0.4, 0, 0, 0, 0, 0),
    offsides=(0, 0.02, 0.1, 0.1, 0.3, 0.8),
    line_breaking_passes=(1, 4, 3, 4, 2, 0.6),
    headed_clearance=(0, 2, 0.8, 0.4, 0.1, 0.4),
    yellow=(0.05, 0.2, 0.2, 0.22, 0.15, 0.15),
)
CEL = dict(
    passes_completed=("passes_completed_total", (0.70, 0.87, 0.80, 0.85, 0.78, 0.72)),
    long_balls_completed=("long_balls_completed_total", (0.38, 0.5, 0.42, 0.5, 0.4, 0.4)),
    crosses_completed=("crosses_completed_total", (0.2, 0.2, 0.25, 0.27, 0.25, 0.2)),
    aerial_duels_won=("aerial_duels_won_total", (0.75, 0.57, 0.5, 0.48, 0.42, 0.42)),
    ground_duels_won=("ground_duels_won_total", (0.6, 0.58, 0.53, 0.51, 0.47, 0.42)),
    dribbles_succeeded=("dribbles_succeeded_total", (0.6, 0.6, 0.55, 0.55, 0.5, 0.47)),
)
NAZ = list(ST_)
RATE = np.array([ST_[k] for k in NAZ]).T
ACC = {k: (NAZ.index(a), np.array(b)) for k, (a, b) in CEL.items()}
WSH = np.array([0, 0.6, 0.5, 1.0, 1.9, 2.8])
STYL = list(NAZ) + ["shots", "finish"]
NS = len(STYL)
URAZY = [
    ("Hamstring injury", 24, 0.2),
    ("Muscle injury", 18, 0.2),
    ("Ankle injury", 26, 0.14),
    ("Knee injury", 38, 0.12),
    ("Groin injury", 20, 0.08),
    ("Calf injury", 20, 0.08),
    ("Cruciate ligament tear", 215, 0.03),
    ("Ill", 6, 0.15),
]


class Swiat:
    """gracze jako rownolegle tablice; id = numer wiersza + 900000"""

    def __init__(s):
        s.g = []
        s.klub = []
        s.hist = []
        s.T = []
        s.W = []
        s.zaj = set()


W = Swiat()
KL = {}
DAY = pd.Timedelta(days=1)


def nazwisko(kraj):
    g = KRAJ[kraj][1]
    while True:
        a, b = NA[g]
        n = f"{R.choice(IM[g])} {R.choice(a)}{R.choice(b)}"
        if n not in W.zaj:
            W.zaj.add(n)
            return n


def nowy(poz, kl, wiek, kraj, rok):
    l = KL[kl]["L"] + KL[kl]["t"]
    peak = l + R.normal(0, 0.34) + (0.25 if wiek < 21 else 0)
    s = peak - 0.012 * max(26 - wiek, 0) ** 1.6 - 0.02 * max(wiek - 30, 0) ** 1.4
    W.g.append(
        dict(
            name=nazwisko(kraj),
            nat=kraj,
            born=pd.Timestamp(rok, 7, 1) - pd.Timedelta(days=int(wiek * 365.25)),
            poz=poz,
            s=s,
            styl=np.exp(R.normal(0, 0.26, NS)),
            foot=(
                "left"
                if poz in ("LB", "LW") and R.random() < 0.85 or R.random() < 0.18
                else "right"
            ),
            h=float(
                np.clip(
                    R.normal({0: 190, 1: 188, 2: 180, 3: 181, 4: 178, 5: 185}[GR[poz]], 5), 165, 203
                )
            ),
            city=str(R.choice(MIASTA)) if kraj == "Poland" else None,
            agent=str(R.choice(AGENCJE)) if R.random() < 0.7 else None,
            kon=pd.Timestamp(rok + int(R.integers(1, 4)), 6, 30),
            klub=kl,
            nr=0,
            szkl=0.0,
            kar=[[kl, pd.Timestamp(rok, 7, 1), None, 0, 0]],
            wzr=R.normal(0, 0.05),
            caps=0,
        )
    )
    return len(W.g) - 1


def kraj_dla(kl):
    k = KL[kl]["kraj"]
    return (
        k
        if R.random() < (0.4 if k == "Poland" else 0.56)
        else str(R.choice([x for x in KRAJ if x != k]))
    )


wiek = lambda i, d: (d - W.g[i]["born"]).days / 365.25


def wycena(i, d):
    g = W.g[i]
    a = wiek(i, d)
    return float(
        np.exp(
            13.1
            + 1.45 * g["s"]
            + (
                0.9
                if a < 21
                else (
                    0.75
                    if a < 24
                    else (
                        0.5
                        if a < 27
                        else 0.1 if a < 29 else -0.45 if a < 31 else -1.15 if a < 33 else -2.0
                    )
                )
            )
            + (-0.5 if g["poz"] == "GK" else 0)
            + g.setdefault("szum", R.normal(0, 0.28))
        )
    )


def kluby():
    n = 8000
    for l, (naz, L, k, kraj, _) in LIGI.items():
        t = np.sort(R.normal(0, 0.27, k))[::-1]
        for j in range(k):
            n += 1
            nm = KLUBY_PL[j] if l == 196 else None
            while nm is None or any(v["n"] == nm for v in KL.values()):
                nm = str(R.choice(OBCE[2])).format(str(R.choice(OBCE[0])) + str(R.choice(OBCE[1])))
            KL[n] = dict(
                n=nm,
                lig=l,
                L=L,
                t=float(t[j]),
                kraj=kraj,
                widz=int(9000 + 9000 * R.random() + 9000 * (j < 4)),
                kol=[
                    str(x)
                    for x in R.choice(
                        [
                            "#b5102a",
                            "#1c4a9b",
                            "#0e5a36",
                            "#f4c300",
                            "#5b1a34",
                            "#e06b12",
                            "#1f7a8c",
                            "#222222",
                            "#6a3fa0",
                            "#c9221c",
                        ],
                        2,
                        replace=False,
                    )
                ],
            )


def kadra(kl):
    return [i for i in KL[kl]["kadra"]]


def zaloz(rok):
    for k in KL:
        KL[k]["kadra"] = []
        for p, n in zip(POZ, SZAB):
            for _ in range(n):
                KL[k]["kadra"].append(
                    nowy(p, k, float(np.clip(R.normal(25.4, 4), 17.2, 35)), kraj_dla(k), rok)
                )
        numery(k)


def numery(k):
    wolne = [n for n in range(1, 60) if n not in {W.g[i]["nr"] for i in KL[k]["kadra"]}]
    for i in KL[k]["kadra"]:
        if not W.g[i]["nr"]:
            W.g[i]["nr"] = wolne.pop(0)


def okno(d, lato):
    """transfery: kto odchodzi, trafia na rynek; kluby od najmocniejszego uzupelniaja braki"""
    rynek = []
    for k in KL:
        zost = []
        for i in KL[k]["kadra"]:
            g = W.g[i]
            a = wiek(i, d)
            nad = g["s"] - (KL[k]["L"] + KL[k]["t"])
            kon = g["kon"] <= d + 30 * DAY
            if a > 35.5 or a > 33 and R.random() < 0.35:
                g["klub"] = None
                g["kar"][-1][2] = d
                continue
            p = (
                0.62
                if kon
                else 0.13 + 0.22 * max(nad - 0.2, 0) / 0.3 + 0.14 * max(-nad - 0.3, 0) / 0.3
            ) * (1 if lato else 0.3)
            if R.random() < p:
                rynek.append((i, k, kon))
            else:
                if kon:
                    g["kon"] = pd.Timestamp(d.year + int(R.integers(1, 4)), 6, 30)
                zost.append(i)
        KL[k]["kadra"] = zost
    wolni = set(range(len(rynek)))
    for k in sorted(KL, key=lambda k: -(KL[k]["L"] + KL[k]["t"]) - R.normal(0, 0.3)):
        c = KL[k]
        cel = c["L"] + c["t"]
        ma = [W.g[i]["poz"] for i in c["kadra"]]
        for p, n in zip(POZ, SZAB):
            for _ in range(n - ma.count(p)):
                kan = [j for j in wolni if W.g[rynek[j][0]]["poz"] == p and rynek[j][1] != k]
                oc = [
                    (
                        -abs(W.g[rynek[j][0]]["s"] + R.normal(0, 0.12) - cel - 0.08) / 0.2
                        + 0.7 * (W.g[rynek[j][0]]["nat"] == c["kraj"])
                        + 0.5 * (KL[rynek[j][1]]["lig"] == c["lig"])
                        - 0.05 * max(wiek(rynek[j][0], d) - 28, 0)
                        + R.normal(0, 0.4),
                        j,
                    )
                    for j in kan
                ]
                b = max(oc) if oc else (-9, None)
                if b[0] > -2.6:
                    j = b[1]
                    wolni.discard(j)
                    i, z, kon = rynek[j]
                    g = W.g[i]
                    v = wycena(i, d)
                    wyp = (not kon) and wiek(i, d) < 24 and R.random() < 0.3
                    fee = None if kon or wyp else float(round(v * np.exp(R.normal(0, 0.35)), -4))
                    dd = d + int(R.integers(0, 50 if lato else 26)) * DAY
                    W.T.append(
                        (
                            i,
                            dd,
                            z,
                            k,
                            "free transfer" if kon else "on loan" if wyp else None,
                            fee,
                            wyp,
                        )
                    )
                    g["kar"][-1][2] = dd
                    g["kar"].append([k, dd, None, 0, 0])
                    g["klub"] = k
                    g["nr"] = 0
                    g["kon"] = pd.Timestamp(d.year + int(R.integers(1, 5)), 6, 30)
                    c["kadra"].append(i)
                else:
                    c["kadra"].append(
                        nowy(
                            p,
                            k,
                            float(R.uniform(17, 20.5)),
                            kraj_dla(k) if R.random() < 0.3 else c["kraj"],
                            d.year,
                        )
                    )
        numery(k)
    for j in wolni:
        g = W.g[rynek[j][0]]
        g["klub"] = None
        g["kar"][-1][2] = d
    print(
        "okno",
        d.date(),
        "na rynku",
        len(rynek),
        "bez klubu",
        len(wolni),
        "graczy ogolem",
        len(W.g),
        flush=True,
    )


def rozwoj(d):
    for g in W.g:
        a = (d - g["born"]).days / 365.25
        g["s"] += (
            0.13
            if a < 21
            else (
                0.085
                if a < 24
                else 0.03 if a < 27 else -0.01 if a < 30 else -0.07 if a < 32 else -0.13
            )
        ) / 2 + R.normal(g["wzr"] / 2, 0.06)
        g["szum"] = 0.8 * g.get("szum", 0) + R.normal(0, 0.12)


def terminarz(t, rok):
    """kazdy z kazdym u siebie i na wyjezdzie; jesien do grudnia, wiosna od lutego"""
    t = list(R.permutation(t))
    n = len(t)
    K = []
    for r in range(n - 1):
        K.append(
            [(t[i], t[n - 1 - i]) if (r + i) % 2 else (t[n - 1 - i], t[i]) for i in range(n // 2)]
        )
        t = [t[0]] + [t[-1]] + t[1:-1]
    K += [[(b, a) for a, b in k] for k in K]
    j = pd.date_range(f"{rok}-07-31", periods=21, freq="7D")
    j = [x for x in j if x not in (j[6], j[11], j[16])]
    w = [x for x in pd.date_range(f"{rok+1}-02-05", periods=17, freq="7D") if True]
    w.pop(7)
    return list(zip((j + w)[: len(K)], K))


KOL = {k: [] for k in ("m", "pm", "sh", "sq", "ln", "cm", "cpm", "ur", "mc", "ts", "tmd")}


def sklad(k, d):
    z = [i for i in KL[k]["kadra"] if W.g[i].get("do") is None or W.g[i]["do"] < d]
    s = {i: W.g[i]["s"] + R.normal(0, 0.13) for i in z}
    uz = set()
    o = []
    for p, c in JEDEN:
        kan = (
            [i for i in z if i not in uz and W.g[i]["poz"] == p]
            or [i for i in z if i not in uz and GR[W.g[i]["poz"]] == GR[p]]
            or [i for i in z if i not in uz and W.g[i]["poz"] != "GK"]
        )
        b = max(kan, key=s.get)
        uz.add(b)
        o.append((b, c))
    r = sorted([i for i in z if i not in uz], key=lambda i: -s[i])
    gk = [i for i in r if W.g[i]["poz"] == "GK"][:1]
    return o, gk + [i for i in r if W.g[i]["poz"] != "GK"][:8]


def mecz(mid, lig, sez, runda, d, h, a, puchar=False):
    staty = d >= pd.Timestamp(STATY, 7, 1)
    sk = {}
    mi = {}
    if not staty:
        x = KL[h]["L"] + KL[h]["t"] - KL[a]["L"] - KL[a]["t"] + 0.18
        gh, ga = (int(R.poisson(np.exp(0.22 + v / 2))) for v in (x, -x))
        KOL["cm" if puchar else "m"].append(
            (mid, lig, sez, str(d.date()), str(runda), h, KL[h]["n"], a, KL[a]["n"], gh, ga)
        )
        return
    for t in (h, a):
        sk[t] = sklad(t, d)
    S = {t: float(np.mean([W.g[i]["s"] for i, _ in sk[t][0]])) for t in (h, a)}
    wynik = {h: 0, a: 0}
    mz = {}
    SH = {h: [], a: []}
    for t in (h, a):
        o, b = sk[t]
        m = {i: 90 for i, _ in o}
        pola = [i for i, c in o if c != 11]
        wch = [i for i in b if W.g[i]["poz"] != "GK"][: int(R.integers(3, 6))]
        for i, j in zip(R.permutation(pola), wch):
            c = int(np.clip(R.normal(70, 11), 46, 89))
            m[int(i)] = c
            m[j] = 90 - c
        if R.random() < 0.025 and b and W.g[b[0]]["poz"] == "GK":
            c = int(R.integers(20, 75))
            m[o[0][0]] = c
            m[b[0]] = 90 - c  # kontuzja bramkarza
        mz[t] = m
    for t, u in ((h, a), (a, h)):
        dif = S[t] - S[u] + (0.09 if t == h else -0.09)
        n = R.poisson(12.2 * np.exp(0.26 * dif))
        ids = list(mz[t])
        g = np.array([GR[W.g[i]["poz"]] for i in ids])
        w = (
            WSH[g]
            * np.array([mz[t][i] for i in ids])
            / 90
            * np.array([W.g[i]["styl"][-2] for i in ids])
            * np.exp(0.25 * (np.array([W.g[i]["s"] for i in ids]) - S[t]))
        )
        kr = RATE[g, NAZ.index("key")] * np.array(
            [mz[t][i] * W.g[i]["styl"][NAZ.index("key")] for i in ids]
        )
        for _ in range(n):
            i = ids[R.choice(len(ids), p=w / w.sum())]
            kar = R.random() < 0.011
            dy = 0.0 if kar else abs(R.normal(0, 8))
            od = 11.0 if kar else float(np.clip(R.gamma(3.2, 4.6) + 3, 3.5, 38))
            xg = (
                0.79
                if kar
                else float(
                    np.clip(
                        0.52
                        * np.exp(-od / 8.2)
                        * (1 - dy / 60)
                        * np.exp(R.normal(0, 0.3))
                        * np.exp(0.12 * dif),
                        0.008,
                        0.75,
                    )
                )
            )
            fin = np.clip(
                1 + 0.15 * np.log(W.g[i]["styl"][-1]) / 0.26 + 0.1 * (W.g[i]["s"] - S[t]), 0.6, 1.5
            )
            gol = R.random() < min(xg * (1 if kar else fin), 0.95)
            cel_ = gol or R.random() < 0.28
            blok = not cel_ and R.random() < 0.38
            p = kr * (np.array(ids) != i)
            k = ids[R.choice(len(ids), p=p / p.sum())] if not kar and R.random() < 0.76 else None
            SH[t].append(
                (
                    i,
                    k,
                    (
                        int(
                            np.clip(
                                (
                                    R.integers(1, 91)
                                    if mz[t][i] >= 90
                                    else (
                                        91 - R.integers(1, mz[t][i] + 1)
                                        if i in sk[t][1]
                                        else R.integers(1, mz[t][i] + 1)
                                    )
                                ),
                                1,
                                90,
                            )
                        )
                        if R.random() > 0.07
                        or i not in mz[t]
                        or (mz[t][i] < 90 and i not in sk[t][1])
                        else 90
                    ),
                    105 - od,
                    34 + R.choice([-1, 1]) * dy,
                    xg,
                    gol,
                    cel_,
                    blok,
                    (
                        "Penalty"
                        if kar
                        else str(
                            R.choice(
                                ["RegularPlay", "FromCorner", "FastBreak", "FreeKick", "SetPiece"],
                                p=[0.67, 0.15, 0.07, 0.05, 0.06],
                            )
                        )
                    ),
                )
            )
            wynik[t] += gol
    fmt = (
        mid,
        lig,
        sez,
        str(d.date()),
        str(runda),
        h,
        KL[h]["n"],
        a,
        KL[a]["n"],
        wynik[h],
        wynik[a],
    )
    KOL["cm" if puchar else "m"].append(fmt)
    for t, u in ((h, a), (a, h)):
        o, b = sk[t]
        pos = dict(o)
        m = mz[t]
        ids = list(m)
        g = np.array([GR[W.g[i]["poz"]] for i in ids])
        mm = np.array([m[i] for i in ids])
        st = np.array([W.g[i]["styl"] for i in ids])
        s = np.array([W.g[i]["s"] for i in ids])
        LL = KL[t]["L"]
        q = np.exp(0.16 * (s - S[u]))[:, None]
        c = R.poisson(
            RATE[g]
            * (mm / 90)[:, None]
            * st[:, : len(NAZ)]
            * np.where(
                np.isin(NAZ, ["dispossessed", "dribbled_past", "fouls_committed", "yellow"]),
                1 / q,
                q,
            )
        )
        C = dict(zip(NAZ, c.T.astype(float)))
        for k, (j, ac) in ACC.items():
            C[k] = R.binomial(
                c[:, j], np.clip(ac[g] + 0.05 * np.log(st[:, j]) + 0.03 * (s - S[u]), 0.05, 0.97)
            ).astype(float)
        sh = SH[t]
        cn = lambda f: np.array([sum(f(z) for z in sh if z[0] == i) for i in ids], float)
        go = cn(lambda z: z[6])
        xg = cn(lambda z: z[5])
        xn = cn(lambda z: z[5] * (z[9] != "Penalty"))
        as_ = np.array([sum(z[1] == i and z[6] for z in sh) for i in ids], float)
        xa = np.array([sum(z[5] for z in sh if z[1] == i) for i in ids], float)
        kp = np.array([sum(z[1] == i for z in sh) for i in ids], float)
        on = [z for z in SH[u] if z[7]]
        con = wynik[u]
        xf = sum(min(z[5] * 2.6, 0.95) for z in on)
        gk = g == 0
        dg = np.clip(wynik[t] - con, -3, 3)
        ra = np.clip(
            6.55
            + 0.42 * (s - S[u])
            + 0.95 * go
            + 0.6 * as_
            + 0.13 * dg * mm / 90
            + 0.02 * (C["tackles"] + C["interceptions"])
            + 0.05 * kp
            + gk * (0.13 * (len(on) - con) - 0.25 * con + 0.3)
            + R.normal(0, 0.42, len(ids)),
            3,
            10,
        )
        cu = KOL["cpm" if puchar else "pm"]
        for j, i in enumerate(ids):
            z = lambda k: C[k][j]
            cu.append(
                (
                    mid,
                    900000 + i,
                    t,
                    W.g[i]["name"],
                    float(mm[j]),
                    round(float(ra[j]), 2) if mm[j] >= 10 else np.nan,
                    t == h,
                    i in pos,
                    float(pos[i]) if i in pos else np.nan,
                    float(W.g[i]["nr"]),
                    bool(gk[j]),
                    int(z("yellow") > 0),
                    0,
                    lig,
                    sez,
                    "xG",
                    go[j],
                    as_[j],
                    xg[j],
                    xn[j],
                    xa[j],
                    float(sum(q_[0] == i and q_[7] for q_ in sh)),
                    float(sum(q_[0] == i for q_ in sh)),
                    float(sum(q_[0] == i and q_[8] for q_ in sh)),
                    kp[j],
                    float(sum(q_[1] == i and q_[5] > 0.3 for q_ in sh)),
                    float(sum(q_[0] == i and q_[5] > 0.3 and not q_[6] for q_ in sh)),
                    float(len(on) - con) if gk[j] else np.nan,
                    float(con) if gk[j] else np.nan,
                    round(xf - con, 3) if gk[j] else np.nan,
                    round(xf, 3) if gk[j] else np.nan,
                    *[z(k) for k in NAZ if k not in ("key", "yellow")],
                    *[z(k) for k in ACC],
                )
            )
            W.g[i]["kar"][-1][3] += 1
            W.g[i]["kar"][-1][4] += int(go[j])
        for i, c_ in o:
            KOL["ln"].append(
                (
                    mid,
                    t,
                    KL[t]["n"],
                    900000 + i,
                    W.g[i]["name"],
                    t == h,
                    True,
                    float(W.g[i]["nr"]),
                    float(c_),
                )
            )
        for i in b:
            KOL["ln"].append(
                (
                    mid,
                    t,
                    KL[t]["n"],
                    900000 + i,
                    W.g[i]["name"],
                    t == h,
                    False,
                    float(W.g[i]["nr"]),
                    np.nan,
                )
            )
        ni = [i for i in KL[t]["kadra"] if W.g[i].get("do") is not None and W.g[i]["do"] >= d]
        for r, l in (("starters", [i for i, _ in o]), ("subs", b), ("unavailable", ni)):
            for i in l:
                KOL["sq"].append(
                    (
                        mid,
                        t,
                        KL[t]["n"],
                        t == h,
                        r,
                        900000 + i,
                        W.g[i]["name"],
                        int(wiek(i, d)),
                        W.g[i].get("mv"),
                        W.g[i]["nat"],
                        {0: 0, 1: 1, 2: 1, 3: 2, 4: 2, 5: 3}[GR[W.g[i]["poz"]]],
                        float(pos[i]) if i in pos else np.nan,
                        "injury" if r == "unavailable" else None,
                        "None",
                    )
                )
        KOL["sh"] += [
            (
                mid,
                mid * 100 + j + (50 if t == a else 0),
                900000 + z[0],
                W.g[z[0]]["name"],
                t,
                t == h,
                z[2],
                np.nan,
                round(z[3], 2),
                round(z[4], 2),
                round(z[5], 4),
                round(min(z[5] * 2.6, 0.95), 3) if z[7] else 0.0,
                "Goal" if z[6] else "AttemptSaved" if z[7] or z[8] else "Miss",
                bool(z[7]),
                bool(z[8]),
                (
                    "LeftFoot"
                    if W.g[z[0]]["foot"] == "left" and R.random() < 0.75 or R.random() < 0.12
                    else "RightFoot"
                ),
                z[9],
                lig,
                sez,
            )
            for j, z in enumerate(sh)
        ]
        pos_ = float(np.clip(50 + 9 * (S[t] - S[u]) + R.normal(0, 6), 25, 75))
        KOL["tmd"].append(
            (
                mid,
                lig,
                sez,
                str(d.date()),
                t,
                KL[t]["n"],
                u,
                t == h,
                wynik[t],
                con,
                round(
                    float(
                        np.clip(
                            KL[t].setdefault("ppda", R.normal(11, 1.6)) + R.normal(0, 2.4), 5, 22
                        )
                    ),
                    2,
                ),
            )
        )
        if lig == 196:
            KL[t].setdefault("dyst", R.normal(112e3, 2.2e3))
            pos_ -= 2.2 * (wynik[t] - con)
            bi = KL[t]["dyst"] + R.normal(0, 2.5e3) + 600 * (con < wynik[t])
            KOL["ts"].append(
                (
                    mid,
                    "home" if t == h else "away",
                    sez,
                    t,
                    KL[t]["n"],
                    pos_,
                    pos_ + 2.2 * (wynik[t] - con) + R.normal(0, 4),
                    bi,
                    bi * 0.51 + R.normal(0, 600),
                    float(xg.sum()),
                    wynik[t],
                    con,
                    float(sum(z[6] and z[2] <= 45 for z in sh)),
                    float(sum(z[6] and z[2] <= 45 for z in SH[u])),
                    0.0,
                )
            )
        for i in m:
            if R.random() < 0.013 * m[i] / 60 * (1.7 if W.g[i]["szkl"] > 0 else 1):
                nz, dn, _ = URAZY[R.choice(len(URAZY), p=[x[2] for x in URAZY])]
                dl = max(3, int(dn * np.exp(R.normal(0, 0.45))))
                do = d + dl * DAY
                W.g[i]["do"] = do
                W.g[i]["szkl"] += 1
                KOL["ur"].append(
                    (
                        900000 + i,
                        nz,
                        str((d + DAY).date()),
                        str(do.date()) if do <= KONIEC else None,
                        float(dl),
                        float(dl // 7),
                        lig,
                    )
                )
    if lig == 196:
        KOL["mc"].append(
            (
                mid,
                sez,
                str(d.date()),
                runda,
                "played",
                h,
                KL[h]["n"],
                a,
                KL[a]["n"],
                wynik[h],
                wynik[a],
                str(
                    int(
                        KL[h]["widz"]
                        * np.clip(R.normal(0.92 + 0.1 * KL[a]["t"], 0.1), 0.4, 1.15)
                        * {2020: 0.05, 2021: 0.6, 2022: 0.8, 2023: 0.9}.get(int(sez[:4]), 1.0)
                    )
                ),
                "Stadion",
            )
        )


def graj():
    kluby()
    zaloz(START)
    mid = 700000
    for y in range(START, KONIEC.year + 1):
        if y > START:
            rozwoj(pd.Timestamp(y, 7, 1))
            okno(pd.Timestamp(y, 7, 1), True)
        sez = f"{y}/{y+1}"
        plan = [
            (d, l, r + 1, h, a)
            for l in LIGI
            for r, (d, p) in enumerate(terminarz([k for k in KL if KL[k]["lig"] == l], y))
            for h, a in p
        ]
        # puchary: po cztery najmocniejsze kluby z kazdej ligi, srody od wrzesnia do grudnia
        top = [
            k
            for l in LIGI
            for k in sorted([k for k in KL if KL[k]["lig"] == l], key=lambda k: -KL[k]["t"])[:4]
        ]
        pu = [
            (c, d, *p)
            for c, o in ((42, 0), (73, 1), (10216, 2))
            for d in pd.date_range(f"{y}-09-16", periods=5, freq="14D")
            for p in R.permutation([k for j, k in enumerate(top) if j % 3 == o][:16]).reshape(-1, 2)
        ]
        plan += [
            (d, c, 0, int(h), int(a)) for c, d, h, a in pu if KL[int(h)]["lig"] != KL[int(a)]["lig"]
        ]
        plan.sort(key=lambda z: (z[0], z[1]))
        zima = False
        kw = None
        for d, l, r, h, a in plan:
            dd = d + int(R.integers(0, 4)) * DAY if l in LIGI else d
            if dd > KONIEC:
                continue
            if not zima and d >= pd.Timestamp(y + 1, 1, 15):
                rozwoj(d)
                okno(pd.Timestamp(y + 1, 1, 5), False)
                zima = True
            k = (d.year, (d.month - 1) // 3)
            if k != kw:
                kw = k
                wyceny(
                    pd.Timestamp(d.year, k[1] * 3 + 1, 1)
                    if d.month > 7 or d.month < 7
                    else pd.Timestamp(d.year, 7, 1)
                )
            mid += 1
            mecz(mid, l, sez, r, dd, h, a, l not in LIGI)
        print("sezon", sez, "mecze", len(KOL["m"]), f"{time.time()-T0:.0f} s", flush=True)
    wyceny(pd.Timestamp(2026, 12, 1))


def wyceny(d):
    for i, g in enumerate(W.g):
        if g["klub"] is None:
            continue
        g["mv"] = float(round(wycena(i, d) * np.exp(R.normal(0, 0.07)), -3))
        W.W.append((900000 + i, str(d.date()), int(g["mv"]), g["klub"], KL[g["klub"]]["n"]))


def zapisz():
    P = KAT / "processed"
    RW = KAT / "raw"
    for p in (
        P,
        RW,
        KAT / "raw_scrape/fotmob/players",
        KAT / "raw_scrape/transfermarkt/injuries",
        KAT / "photos/clubs",
    ):
        p.mkdir(parents=True, exist_ok=True)
    (KAT / "DEMO").write_text(
        "Wszystkie kluby, gracze i wyniki sa wymyslone. Dane tworzy demo/generuj.py.\n"
    )
    json.dump(
        {str(k): v[0] for k, v in LIGI.items()}, open(KAT / "ligi.json", "w"), ensure_ascii=False
    )
    w = lambda n, r, c: pd.DataFrame(r, columns=c.split()).to_parquet(P / f"{n}.parquet")
    mc = "match_id competition_id season date round home_id home away_id away home_score away_score"
    for n, k in (("matches", "m"), ("cups_matches", "cm")):
        x = pd.DataFrame(KOL[k], columns=mc.split())
        x["status"] = "finished"
        x["has_player_stats"] = x.season.str[:4].astype(int) >= STATY
        (x if n == "matches" else x[x.season >= "2025"]).to_parquet(P / f"{n}.parquet")
    pc = (
        "match_id player_id team_id name minutes rating is_home is_starter position_id shirt_number is_goalkeeper yellow_cards red_cards competition_id season coverage_level goals assists xg xg_non_penalty xa shots_on_target total_shots shots_blocked chances_created big_chances_created big_chances_missed saves goals_conceded goals_prevented xgot_faced "
        + " ".join(k for k in NAZ if k not in ("key", "yellow"))
        + " "
        + " ".join(ACC)
    )
    for n, k in (("player_match", "pm"), ("cups_player_match", "cpm")):
        x = pd.DataFrame(KOL[k], columns=pc.split())
        x["shots_off_target"] = x.total_shots - x.shots_on_target - x.shots_blocked
        x["duels_won"] = x.ground_duels_won + x.aerial_duels_won
        x["duels_lost"] = x.ground_duels_won_total + x.aerial_duels_won_total - x.duels_won
        x["touches"] = (
            x.passes_completed_total * 1.18
            + x.dribbles_succeeded_total
            + x.recoveries * 0.6
            + x.total_shots
            + 3 * x.minutes / 90
        )
        x["defensive_actions"] = x.tackles + x.interceptions + x.blocks + x.clearances
        for c in (
            "corners",
            "penalties_conceded",
            "penalties_won",
            "errors_led_to_shot",
            "error_led_to_goal",
            "hit_woodwork",
            "own_goal",
        ):
            x[c] = 0.0
        (x if n == "player_match" else x[x.season >= "2025"]).to_parquet(P / f"{n}.parquet")
    w(
        "shots",
        KOL["sh"],
        "match_id shot_id player_id player_name team_id is_home minute minute_added x y xg xgot result is_on_target is_blocked shot_type situation competition_id season",
    )
    w(
        "lineups",
        KOL["ln"],
        "match_id team_id team_name player_id player_name is_home is_starter shirt_number position_id",
    )
    pucharowe = {r[0] for r in KOL["cm"]}
    w(
        "gotowe_squad_match",
        KOL["sq"],
        "match_id team_id team home role player_id name age mv country usual_pos position_id unav unav_ret",
    )
    w(
        "gotowe_values",
        [(i, d, v, None, None, t, n) for i, d, v, t, n in W.W],
        "player_id date value lo hi team_id team",
    )
    n_ = lambda k: KL[k]["n"]
    w(
        "gotowe_transfers",
        [
            (
                900000 + i,
                W.g[i]["name"],
                str(d)[:10],
                a,
                n_(a),
                b,
                n_(b),
                tx,
                f,
                l,
                None,
                W.g[i].get("mv"),
            )
            for i, d, a, b, tx, f, l in W.T
        ],
        "player_id name date from_id from_club to_id to_club fee_text fee loan type mv",
    )
    zyje = [i for i, g in enumerate(W.g)]
    w(
        "gotowe_profiles",
        [
            (
                900000 + i,
                g["name"],
                str(g["born"])[:10],
                float(g["klub"]) if g["klub"] else np.nan,
                n_(g["klub"]) if g["klub"] else None,
                False,
                str(g["kon"])[:10] if g["klub"] else "",
                "active",
            )
            for i, g in enumerate(W.g)
        ],
        "player_id name born team_id team on_loan contract status",
    )
    ek = [(i, g) for i, g in enumerate(W.g) if g["klub"] and KL[g["klub"]]["lig"] == 196]
    w(
        "squads",
        [
            (
                g["klub"],
                n_(g["klub"]),
                "x",
                900000 + i,
                g["name"],
                str(g["born"])[:10],
                g["nat"],
                KRAJ[g["nat"]][0],
                FMP[g["poz"]],
                float(g["nr"]),
                round(g["h"]),
                g.get("mv"),
            )
            for i, g in ek
        ],
        "team_id team_name squad_group player_id name birth_date nationality nationality_code position shirt_number height_cm market_value_eur",
    )
    w(
        "players",
        [
            (
                900000 + i,
                g["name"],
                str(g["born"])[:10],
                g["nat"],
                FMP[g["poz"]],
                round(g["h"]),
                g["foot"],
                n_(g["klub"]) if g["klub"] else None,
                float(g["klub"]) if g["klub"] else np.nan,
                g.get("mv"),
                str(g["kon"])[:10] if g["klub"] else None,
                float(g["nr"]),
            )
            for i, g in enumerate(W.g)
        ],
        "player_id name birth_date nationality position height_cm foot club team_id market_value_eur contract_end shirt_number",
    )
    w(
        "id_map",
        [
            (900000 + i, g["name"], str(g["born"])[:10], float(5000000 + i), float(100000 + i))
            for i, g in enumerate(W.g)
        ],
        "player_id name birth_date tm_id id90",
    )
    w(
        "tm_injuries",
        [(p, p + 4100000, "x", z, a, b, d, m, l) for p, z, a, b, d, m, l in KOL["ur"]],
        "player_id tm_id season injury date_from date_to days games_missed competition_id",
    )
    w(
        "team_match_derived",
        KOL["tmd"],
        "match_id competition_id season date team_id team_name opponent_id is_home goals_for goals_against ppda_est",
    )
    w(
        "ekstraklasa_matchcenter_matches",
        KOL["mc"],
        "match_id season date week status home_team_id home_team_name away_team_id away_team_name home_score away_score attendance venue",
    )
    w(
        "ekstraklasa_team_match_stats",
        KOL["ts"],
        "match_id team_type season team_id team_name possession_percentage__total possession_percentage__first_half distance__total distance__first_half expected_goals__total goals__total goals_conceded__total goals__first_half goals_conceded__first_half total_red_card__total",
    )
    # bieganie i oficjalne statystyki ligi glownej
    p = pd.DataFrame(KOL["pm"], columns=pc.split())
    p = p[p.competition_id == 196].copy()
    p["kar"] = 0.0
    kg = {}
    for s in KOL["sh"]:
        if s[15] == "Penalty" and s[12] == "Goal":
            kg[s[0], s[2]] = kg.get((s[0], s[2]), 0) + 1
    p["kar"] = [float(kg.get(k, 0)) for k in zip(p.match_id, p.player_id)]
    q = (
        p.groupby(["season", "player_id"])
        .agg(
            name=("name", "last"),
            gk=("is_goalkeeper", "max"),
            mins_played=("minutes", "sum"),
            goals=("goals", "sum"),
            att_pen_goal=("kar", "sum"),
            total_shots=("total_shots", "sum"),
            expected_goals=("xg", "sum"),
            expected_goals_nonpenalty=("xg_non_penalty", "sum"),
            expected_assists=("xa", "sum"),
        )
        .reset_index()
    )
    q["season"] = q.season.str.replace("/", "-")
    q["lastName"] = q.name.str.split().str[-1]
    q["birth_date"] = [str(W.g[i - 900000]["born"])[:10] for i in q.player_id]
    q["player_type"] = np.where(q.gk, "goalkeeper", "field")
    q.drop(columns=["gk", "player_id"]).to_parquet(P / "ekstraklasa_player_stats.parquet")
    f = q[(q.season == "2025-2026") & ~q.gk].copy()
    a = np.array([wiek(i - 900000, KONIEC) for i in f.player_id])
    gp = [GR[W.g[i - 900000]["poz"]] for i in f.player_id]
    f["fotmob_player_id"] = f.player_id.astype(float)
    f["top_speed"] = (
        32.6
        + np.array([0, -0.5, 0.5, -0.4, 0.6, 0.4])[gp]
        - 0.06 * np.maximum(a - 28, 0)
        + R.normal(0, 0.9, len(f))
    ).round(2)
    f["distance_m_per90"] = (
        np.array([0, 9700, 10300, 11200, 10600, 10100])[gp] + R.normal(0, 380, len(f))
    ).round()
    f["sprints_per90"] = (
        np.array([0, 7, 14, 10, 16, 14])[gp] * np.exp(R.normal(0, 0.22, len(f)))
    ).round(1)
    f.drop(columns=["gk"]).to_parquet(P / "ekstraklasa_physical.parquet")
    for i in range(len(W.g)):
        (
            (KAT / f"raw_scrape/transfermarkt/injuries/{5000000+i}.txt").touch()
            if W.g[i]["klub"]
            else None
        )
    c = lambda n, r, k: pd.DataFrame(r, columns=k.split()).to_csv(RW / f"{n}.csv.gz", index=False)
    c(
        "players",
        [
            (
                5000000 + i,
                g["name"],
                2026 if g["klub"] else 2022,
                g["klub"],
                n_(g["klub"]) if g["klub"] else None,
                g["nat"],
                g["city"],
                g["nat"],
                str(g["born"]),
                TMP[g["poz"]],
                g["foot"],
                round(g["h"]),
                str(g["kon"]) if g["klub"] else None,
                g["agent"],
                None,
            )
            for i, g in enumerate(W.g)
        ],
        "player_id name last_season current_club_id current_club_name country_of_birth city_of_birth country_of_citizenship date_of_birth sub_position foot height_in_cm contract_expiration_date agent_name international_caps",
    )
    c(
        "player_valuations",
        [(i + 4100000, d, int(round(v * np.exp(R.normal(0, 0.3)), -3))) for i, d, v, _, _ in W.W],
        "player_id date market_value_in_eur",
    )
    c(
        "transfers",
        [
            (5000000 + i, str(d)[:10], a, b, n_(a), n_(b), f or 0.0, W.g[i]["name"])
            for i, d, a, b, _, f, _ in W.T
        ],
        "player_id transfer_date from_club_id to_club_id from_club_name to_club_name transfer_fee player_name",
    )
    c(
        "clubs",
        [(k, v["n"], LIGI[v["lig"]][4]) for k, v in KL.items()],
        "club_id name domestic_competition_id",
    )
    G = [
        (m[0], LIGI[m[1]][4], int(m[2][:4]), m[3], m[5], m[7], m[9], m[10], "domestic_league")
        for m in KOL["m"]
        if LIGI[m[1]][4]
    ] + [
        (
            m[0],
            {42: "CL", 73: "EL", 10216: "UCOL"}[m[1]],
            int(m[2][:4]),
            m[3],
            m[5],
            m[7],
            m[9],
            m[10],
            "international_cup",
        )
        for m in KOL["cm"]
        if m[3] < "2026-07"
    ]
    gk = "game_id competition_id season date home_club_id away_club_id home_club_goals away_club_goals competition_type"
    c("games", G, gk)
    top = {m[0]: (m[3], LIGI[m[1]][4]) for m in KOL["m"] if m[1] in (47, 87)}
    c(
        "appearances",
        [(p[1] + 4100000, p[2], *top[p[0]]) for p in KOL["pm"] if p[0] in top],
        "player_id player_club_id date competition_id",
    )
    import duckdb

    f = KAT / "tm.duckdb"
    f.unlink(missing_ok=True)
    d = duckdb.connect(str(f))
    g = pd.DataFrame(G, columns=gk.split())
    g["date"] = pd.to_datetime(g.date)
    d.register("g", g)
    d.execute("create table games as select * from g")
    d.close()
    # 90minut i kursy: ta sama liga, inny format pliku
    m = pd.DataFrame(KOL["m"], columns=mc.split())
    m = m[m.competition_id == 196]
    p = pd.DataFrame(KOL["pm"], columns=pc.split())
    p = p[p.competition_id == 196]
    p["season"] = p.season.str[:4].astype(int)
    q = (
        p.groupby(["season", "team_id", "player_id", "name"])
        .agg(apps=("match_id", "size"), minutes=("minutes", "sum"), goals=("goals", "sum"))
        .reset_index()
        .rename(columns={"team_id": "club_id"})
    )
    q["player_id"] -= 800000
    q.to_csv(KAT / "90minut_minutes_league.csv", index=False)
    q["country"] = [
        {"Poland": "Polska"}.get(W.g[i - 100000]["nat"], W.g[i - 100000]["nat"])
        for i in q.player_id
    ]
    q[["season", "club_id", "player_id", "name", "country"]].to_csv(
        KAT / "90minut_squads.csv", index=False
    )
    t = m.home_id.map(lambda k: KL[k]["t"]) - m.away_id.map(lambda k: KL[k]["t"]) + 0.18
    ph = 1 / (1 + np.exp(-(1.35 * t - 0.35)))
    pa = 1 / (1 + np.exp(-(-1.35 * t - 0.75)))
    pd_ = (1 - ph - pa).clip(0.15, 0.35)
    su = ph + pa + pd_
    pd.DataFrame(
        dict(
            Season=m.season,
            Date=pd.to_datetime(m.date).dt.strftime("%d/%m/%Y"),
            Home=m.home,
            Away=m.away,
            HG=m.home_score,
            AG=m.away_score,
            Res=np.select(
                [m.home_score > m.away_score, m.home_score < m.away_score], ["H", "A"], "D"
            ),
            AvgCH=(0.95 * su / ph).round(2),
            AvgCD=(0.95 * su / pd_).round(2),
            AvgCA=(0.95 * su / pa).round(2),
        )
    ).to_csv(RW / "POL.csv", index=False)
    for i, g in enumerate(W.g):
        if not g["klub"]:
            continue
        ka = [
            dict(
                team=n_(k),
                teamId=k,
                startDate=str(a)[:10] + "T00:00:00",
                endDate=str(b)[:10] + "T00:00:00" if b is not None else None,
                active=b is None,
                appearances=str(n),
                goals=str(z),
            )
            for k, a, b, n, z in g["kar"]
            if n or b is None
        ][::-1]
        json.dump(
            dict(
                data=dict(
                    id=900000 + i,
                    name=g["name"],
                    birthDate=dict(utcTime=str(g["born"])[:10] + "T00:00:00.000Z"),
                    playerInformation=[
                        dict(countryCode=KRAJ[g["nat"]][0], value=dict(fallback=g["nat"]))
                    ],
                    careerHistory=dict(careerItems=dict(senior=dict(teamEntries=ka))),
                )
            ),
            gzip.open(KAT / f"raw_scrape/fotmob/players/{900000+i}.json.gz", "wt"),
        )
    for k, v in KL.items():
        a, b = v["kol"]
        (KAT / f"photos/clubs/{k}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 64 64"><path d="M8 6h48v26c0 15-12 23-24 27C20 55 8 47 8 32Z" fill="{a}"/><path d="M32 6h24v26c0 15-12 23-24 27Z" fill="{b}"/><text x="32" y="39" font-family="Arial" font-weight="700" font-size="20" text-anchor="middle" fill="#fff">{"".join(x[0] for x in v["n"].split()[:2]).upper()}</text></svg>'
        )


if __name__ == "__main__":
    T0 = time.time()
    shutil.rmtree(KAT, ignore_errors=True)
    graj()
    zapisz()
    print(
        "gotowe",
        KAT,
        f"{time.time()-T0:.0f} s",
        "mecze",
        len(KOL["m"]),
        "wystepy",
        len(KOL["pm"]),
        "gracze",
        len(W.g),
        "urazy",
        len(KOL["ur"]),
        "transfery",
        len(W.T),
    )
