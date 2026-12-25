"""Uzasadnienie propozycji transferu i podpowiedzi do porownania. Kazde zdanie wynika z liczby w danych; czego nie wiemy, tego nie piszemy."""

import math, numpy as np
from engine.czas import KONS as FREE, kiedy

AREA = {
    "GK": ["Gra nogami", "Gra na przedpolu"],
    "CB": ["Pojedynki", "Obrona", "Gra piłką"],
    "FB": ["Kreacja", "Obrona", "Pojedynki", "Gra piłką", "Drybling"],
    "CM": ["Gra piłką", "Obrona", "Kreacja", "Pojedynki", "Drybling", "Finalizacja"],
    "AM": ["Kreacja", "Drybling", "Finalizacja", "Pojedynki", "Gra piłką"],
    "ST": ["Finalizacja", "Pojedynki", "Kreacja", "Gra piłką"],
}
ADJ = {
    "GK": "bramkarzy",
    "CB": "stoperów",
    "FB": "bocznych obrońców",
    "CM": "środkowych pomocników",
    "AM": "graczy ofensywnych",
    "ST": "napastników",
}
eur = lambda v: (
    (f"{v/1e6:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " mln €")
    if v >= 1e6
    else f"{round(v/1e4)*10:.0f} tys. €"
)
kon = lambda p: "do " + p["contract"][5:7] + "." + p["contract"][:4]
free = lambda p: bool(p.get("contract")) and p["contract"] <= FREE


def lata(a):
    n = int(a)
    return f"{n} {'lata' if n%10 in(2,3,4) and n%100//10!=1 else 'lat'}"


STY = {
    "pos": ("posiadanie piłki", ["passes_completed", "pass_acc", "passes_into_final_third"]),
    "dir": ("gra bezpośrednia", ["aerial_duels_won", "aer", "duel"]),
    "rec": ("mocny odbiór", ["tackles", "interceptions", "recoveries"]),
}


def weights(style, cs):
    """wagi trzech cech stylu; 'klub' = to, w czym klub wyraznie odstaje od ligi"""
    if style in STY:
        return {style: 1.0}
    if style == "klub" and cs:
        w = {"pos": cs["pos"] - 50, "dir": (cs["dir"] + cs["air"]) / 2 - 50, "rec": cs["rec"] - 50}
        w = {k: v for k, v in w.items() if v >= 12}
        return {k: v / sum(w.values()) for k, v in w.items()} if w else {}
    return {}


def fit(p, w):
    """0-100: jak bardzo wlasna gra zawodnika (percentyle w jego lidze) pasuje do wybranego stylu"""
    st = p["st"] or {}
    s = n = 0
    for k, v in w.items():
        q = [st[c][1] for c in STY[k][1] if c in st]
        if q:
            s += v * sum(q) / len(q)
            n += v
    return s / n if n >= 0.5 else None


def weak(p):
    """powody, dla ktorych klub moze szukac nastepcy: (waga, [powody])"""
    s = 0
    w = []
    if free(p):
        s += 1.5
        w.append("kontrakt " + kon(p))
    if p.get("loan"):
        s += 0.8
        w.append("jest tylko wypożyczony")
    if p["age"] and p["age"] >= 31:
        s += 0.8
        w.append(lata(p["age"]))
    if p["lvl"] is not None and p["lvl"] < 45:
        s += (50 - p["lvl"]) / 25
        w.append(f"poziom {p['lvl']:.0f}")
    if p["lvl"] is None and p["g"] != "GK":
        s += 0.5
        w.append("za mało gry na ocenę")
    return s, w


def replace(p, core):
    """ktorego z podstawowych graczy najsensowniej zastapic: ta sama strona, potem najsilniejszy powod"""
    s = [c for c in core if p["side"] in ("L", "P") and c["side"] == p["side"]] or core
    return max(s, key=lambda c: weak(c)[0]) if s else None


def lack(ps, core):
    """-1..1: jak mocny jest gracz w tym, w czym podstawowi gracze klubu na tej pozycji sa slabsi od polowy ligi. Na 2995 transferach wplyw na minuty byl maly, wiec waga tez jest mala"""
    if not ps:
        return []
    a = AREA[ps[0]["g"]]
    w = {}
    for k in a:
        v = [c["areas"][k] for c in core if c.get("areas") and k in c["areas"]]
        if v and sum(v) / len(v) < 55:
            w[k] = 55 - sum(v) / len(v)
    n = sum(w.values())
    return [
        (
            0.0
            if n < 8 or not p.get("areas")
            else sum(m * (p["areas"].get(k, 50) - 50) / 50 for k, m in w.items()) / n
        )
        for p in ps
    ]


def precedents(p, ARR):
    """gracze, ktorzy przyszli do Ekstraklasy z tej samej ligi; przyklady z tej samej pozycji, najblizsi cena"""
    q = ARR[ARR.lig == p["lig"]]
    if p["ek"] or len(q) < 4:
        return None
    z = q[(q.pg == p["g"]) & (q.player_id != p["id"])]
    z = z.assign(d=(np.log(z.mv) - math.log(p["value"])).abs()).sort_values("d").head(3)
    return dict(
        n=len(q),
        ok=int((q.sh >= 0.5).sum()),
        ex=[
            [r.nm, int(r.player_id), r.kl, round(float(r.sh) * 100), int(r.t.year)]
            for r in z.itertuples()
        ],
    )


def case(
    p,
    club,
    core,
    better,
    pmin,
    ws,
    prec,
    rich,
    fee,
    za,
    ry,
    plan,
    ft=None,
    wg=None,
    card=None,
    after=None,
):
    r = replace(p, core)
    av = {
        a: float(np.mean([c["areas"][a] for c in core if c.get("areas") and a in c["areas"]]))
        for a in AREA[p["g"]]
        if any(c.get("areas") and a in c["areas"] for c in core)
    }
    A = p.get("areas") or {}
    D = [(a, A[a], av[a]) for a in AREA[p["g"]] if a in A and a in av]
    add = sorted(
        [d for d in D if d[1] >= 65 and d[2] <= 52 and d[1] - d[2] >= 20], key=lambda d: d[2] - d[1]
    )
    pts = []
    if r:
        w = weak(r)[1]
        if better is not None and better >= 0.6:
            h = f"Może wejść w miejsce gracza {r['name']}" + (f" ({', '.join(w)})" if w else "")
        elif better is not None and better < 0.4:
            h = f"Na dziś raczej zmiennik niż ktoś lepszy od gracza {r['name']}"
        else:
            h = f"Konkurent dla gracza {r['name']}" + (f" ({', '.join(w)})" if w else "")
    else:
        h = "Klub nie ma dziś na tej pozycji nikogo z regularną grą"
    if plan == "invest" and p["q"]:
        h += f". Prognoza wartości na rok: {p['q'][2]*100:+.0f}%".replace("-", "−")
    if better is not None and r:
        pts.append(
            [
                "Poziom",
                f"Szansa, że w Ekstraklasie będzie grał lepiej niż {r['name']}: {better*100:.0f}%. Szansa na połowę minut w tym klubie: {pmin*100:.0f}%.",
            ]
        )
    elif pmin is not None:
        pts.append(
            [
                "Poziom",
                f"Szansa na połowę minut w tym klubie: {pmin*100:.0f}%."
                + (
                    " Bramkarzy nie porównujemy liczbą, decyduje obserwacja."
                    if p["g"] == "GK"
                    else ""
                ),
            ]
        )
    if after is not None and p["mk"] is not None:
        pts[0][
            1
        ] += f" Dziś ma {p['mk']:.0f} na 100 w skali Ekstraklasy, ale po przeprowadzce takim graczom zostawało zwykle około {after}."
    if add:
        a, x, y = add[0]
        pts.append(
            [
                "Czego brakuje w składzie",
                f"{a}: {min(x,99):.0f} na 100 w swojej lidze, a u podstawowych {ADJ[p['g']]} klubu średnio {y:.0f}."
                + (
                    f" Podobnie {add[1][0].lower()}: {min(add[1][1],99):.0f} wobec {add[1][2]:.0f}."
                    if len(add) > 1
                    else ""
                ),
            ]
        )
    if ft is not None:
        pts.append(
            [
                "Styl",
                f"Zgodność z wybranym stylem: {ft:.0f} na 100 ({', '.join(STY[k][0] for k in wg)}).",
            ]
        )
    if ws and p["side"] == ws[0]:
        pts.append(
            [
                "Strona boiska",
                f"Gra po {'lewej' if ws[0]=='L' else 'prawej'} stronie, gdzie klub ma wyraźnie słabszą obsadę.",
            ]
        )
    if free(p):
        pts.append(
            [
                "Cena",
                f"Kontrakt {kon(p)}, więc {'już zimą' if kiedy(p['contract'])=='zimą' else 'latem'} może przyjść bez kwoty odstępnego. Rynek wycenia go na {eur(p['value'])}.",
            ]
        )
    else:
        pts.append(
            [
                "Cena",
                f"Podobni kosztowali zwykle {eur(fee[0])} – {eur(fee[2])}."
                + (
                    f" Według modelu gra jest warta {eur(p['fair'])}, a rynek daje {eur(p['value'])}."
                    if p["gap"] is not None and p["gap"] >= 0.15
                    else ""
                ),
            ]
        )
    if za:
        pts.append(["Atut", za[0] + "."])
    if p.get("zas") is not None:
        pts.insert(
            1,
            [
                "Zasięg",
                f"{'Realny do ściągnięcia' if p['zas']>=20 else 'Trudny do ściągnięcia' if p['zas']>=10 else 'Raczej poza zasięgiem'}: {p['zas']} na 100 graczy, którzy naprawdę przyszli do ligi, było trudniej dostępnych.",
            ],
        )
    k = []
    if rich is not None and rich >= 2:
        k.append(
            f"Gra w klubie z około {rich:.0f} razy droższą kadrą, więc pensja może być za wysoka"
        )
    k += ry
    if card is not None and card <= 10 and len(k) < 3:
        k.append(
            f"Częściej dostaje żółte kartki niż {100-card:.0f}% graczy na tej pozycji, a to zwykle się powtarza"
        )
    return dict(
        head=h + ".",
        repl=r and dict(id=r["id"], name=r["name"], lvl=r["lvl"]),
        better=better,
        pts=pts[:7],
        cmp=[[a, round(x), round(y)] for a, x, y in D],
        prec=prec,
        risk=k[:3],
    )


# ---------- podpowiedzi do porownania ----------
def suggest(p, P, dist, lev, skip=()):
    """kilka roznych powodow, dla ktorych warto kogos zestawic z p; kazdy gracz najwyzej raz"""
    if not p["st"]:
        return []
    sd = (
        lambda x: p["side"] not in ("L", "P")
        or x["side"] not in ("L", "P")
        or x["side"] == p["side"]
        or p["g"] not in ("FB", "AM")
    )
    C = [
        x
        for x in P
        if x["id"] != p["id"]
        and x["id"] not in skip
        and x["g"] == p["g"]
        and x["st"]
        and x["mins"] >= 700
        and x["value"]
        and sd(x)
    ]
    Z = {x["id"]: dist(p, x) for x in C}
    C = [x for x in C if Z[x["id"]] < 900]
    if not C:
        return []
    L = lev(p)
    v = p["value"]
    top = lambda x: max(x["roles"], key=x["roles"].get) if x["roles"] else None
    R = top(p)
    used = set(skip)
    out = []
    sm = lambda x: round(100 - Z[x["id"]])
    lv = lambda x: lev(x) if lev(x) is not None else -99
    near = np.quantile([Z[x["id"]] for x in C], 0.12)

    def put(k, t, cond, key, why):
        z = sorted([x for x in C if x["id"] not in used and cond(x)], key=key)[:1]
        for x in z:
            used.add(x["id"])
            out.append(dict(k=k, t=t, id=x["id"], why=why(x), sim=sm(x)))

    role = lambda x: f"ten sam typ: {R.lower()}" if R and top(x) == R else f"zbliżone statystyki"
    put(
        "styl",
        "Najbardziej podobny",
        lambda x: True,
        lambda x: Z[x["id"]],
        lambda x: f"{role(x).capitalize()}, styl zgodny w {sm(x)}%",
    )
    if v:
        put(
            "tanszy",
            "Podobny, ale tańszy",
            lambda x: x["value"] <= 0.6 * v
            and Z[x["id"]] <= near * 1.25
            and (L is None or p["g"] == "GK" or lv(x) >= L - 12),
            lambda x: Z[x["id"]] + 8 * x["value"] / v,
            lambda x: f"{eur(x['value'])} zamiast {eur(v)}, styl zgodny w {sm(x)}%",
        )
    if L is not None and p["g"] != "GK":
        put(
            "lepszy",
            "Lepsza wersja",
            lambda x: lv(x) >= L + 8
            and Z[x["id"]] <= near * 1.3
            and (not v or x["value"] <= 4 * v),
            lambda x: Z[x["id"]],
            lambda x: f"Podobny styl, wyższy poziom: {lv(x):.0f} wobec {L:.0f}",
        )
    if p["age"] and p["age"] >= 22:
        put(
            "mlodszy",
            "Podobny, ale młodszy",
            lambda x: x["age"]
            and x["age"] <= p["age"] - 3
            and Z[x["id"]] <= near * 1.25
            and (L is None or p["g"] == "GK" or lv(x) >= L - 20),
            lambda x: Z[x["id"]],
            lambda x: f"Ma {lata(x['age'])}, o {int(p['age'])-int(x['age'])} mniej, styl zgodny w {sm(x)}%",
        )
    put(
        "liga",
        "Rywal z Ekstraklasy",
        lambda x: (
            x["ek"] and x["team"] != p["team"] and lev(x) is not None
            if p["g"] != "GK"
            else x["ek"] and x["team"] != p["team"]
        ),
        lambda x: (abs(lv(x) - L) if L is not None else 0)
        + (25 * abs(math.log(x["value"] / v)) if v else 0)
        + 0.3 * Z[x["id"]],
        lambda x: f"Gra na tej samej pozycji w klubie {x['club']}"
        + (", za podobną cenę" if v and 0.6 <= x["value"] / v <= 1.6 else ""),
    )
    if L is not None and v and R:
        put(
            "inny",
            "Inny typ na tę pozycję",
            lambda x: top(x) != R
            and (x["roles"] or {}).get(top(x), 0) >= 75
            and abs(lv(x) - L) <= 10
            and 0.5 <= x["value"] / v <= 2,
            lambda x: -Z[x["id"]] + abs(lv(x) - L),
            lambda x: f"{top(x)} zamiast: {R.lower()}, przy podobnym poziomie i cenie",
        )
    return out
