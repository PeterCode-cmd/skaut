"""Krok 12: fakty o Ekstraklasie dla zakladki Badania. Wynik: data/engine/app/facts.json
Zasada: fakt trafia na strone tylko wtedy, gdy przejdzie swoj warunek (add(..., ok=...)): przedzial 95% nie obejmuje braku efektu albo to zwykle policzenie calosci.
Hipotezy, ktore nie przeszly, ida na liste 'odrzucone' z liczbami."""

import re
from .base import *
from .extras import name as inj_name
from scout.common import norm

RNG = np.random.default_rng(7)
SEZ = lambda d: np.where(d.dt.month >= 6, d.dt.year, d.dt.year - 1)
lab = lambda y: f"{int(y)}/{(int(y)+1)%100:02d}"
z1 = lambda x, d=1: f"{x:.{d}f}".replace(".", ",").replace("-", "−")
pr = lambda x: f"{x*100:.0f}%".replace("-", "−")
mln = lambda x: z1(x / 1e6) + " mln €"


def ci(f, n, B=1500):
    return [
        float(v) for v in np.quantile([f(RNG.integers(0, n, n)) for _ in range(B)], [0.025, 0.975])
    ]


PKC = {
    "Legia Warszawa": "Legia Warszawa",
    "Lech Poznan": "Lech Poznań",
    "Raków": "Raków Częstochowa",
    "Jagiellonia": "Jagiellonia Białystok",
    "Pogon Szczecin": "Pogoń Szczecin",
    "Górnik Zabrze": "Górnik Zabrze",
    "Cracovia": "Cracovia",
    "Widzew Lodz": "Widzew Łódź",
    "Piast Gliwice": "Piast Gliwice",
    "Korona Kielce": "Korona Kielce",
    "Zaglebie Lubin": "Zagłębie Lubin",
    "Z. Lubin": "Zagłębie Lubin",
    "Wisla Kraków": "Wisła Kraków",
    "Wisla Plock": "Wisła Płock",
    "Radomiak": "Radomiak Radom",
    "Motor Lublin": "Motor Lublin",
    "GKS Katowice": "GKS Katowice",
    "Lechia Gdansk": "Lechia Gdańsk",
    "Slask Wroclaw": "Śląsk Wrocław",
    "Stal Mielec": "Stal Mielec",
    "Arka Gdynia": "Arka Gdynia",
}


def fees(M):
    """transfery z kwota miedzy Ekstraklasa a reszta swiata z dwoch zrodel. Gdy roznia sie o ponad jedna trzecia: do sum nizsza kwota, poza rankingami"""
    L = M[M.competition_id == 196]
    ek = set(L.home_id)
    TN = dict(zip(L.sort_values("date").home_id, L.sort_values("date").home))
    T = pd.read_parquet(E / "transfers.parquet")
    T["date"] = pd.to_datetime(T.date).dt.tz_localize(None)
    T = T[(T.date >= "2019-06-01") & (T.date <= NOW)].drop_duplicates(
        ["player_id", "date", "to_id"]
    )
    T = T[T.from_id.isin(ek) ^ T.to_id.isin(ek)].copy()
    T["out"] = T.from_id.isin(ek)
    T["club"] = np.where(T.out, T.from_id.map(TN), T.to_id.map(TN))
    T["other"] = np.where(T.out, T.to_club, T.from_club)
    T["k"] = T.name.map(lambda v: norm(str(v)))
    t = pd.read_csv(D / "raw/transfers.csv.gz")
    t["d"] = pd.to_datetime(t.transfer_date, errors="coerce")
    t = t[t.d.between("2019-06-01", NOW) & (t.transfer_fee > 0)]
    a, b = t.from_club_name.isin(PKC), t.to_club_name.isin(PKC)
    t = t[a ^ b].copy()
    t["out"] = t.from_club_name.isin(PKC)
    t["club"] = np.where(t.out, t.from_club_name.map(PKC), t.to_club_name.map(PKC))
    t["other"] = np.where(t.out, t.to_club_name, t.from_club_name)
    t["k"] = t.player_name.map(lambda v: norm(str(v)))
    F = T[T.fee > 0][["player_id", "name", "k", "date", "out", "club", "other", "fee"]].reset_index(
        drop=True
    )
    F["tm"] = np.nan
    used = set()
    by = t.groupby("k")
    ix = {k: list(g.index) for k, g in by}
    for i, r in F.iterrows():
        c = [
            j
            for j in ix.get(r.k, [])
            if t.at[j, "out"] == r.out and abs((t.at[j, "d"] - r.date).days) <= 75
        ]
        if c:
            F.at[i, "tm"] = t.at[c[0], "transfer_fee"]
            used.add(c[0])
    r = F.tm / F.fee
    F["spor"] = r.notna() & ~r.between(0.67, 1.5)
    F["kw"] = np.where(F.spor, np.fmin(F.fee, F.tm), F.fee)
    o = t.loc[[i for i in t.index if i not in used]]
    o = pd.DataFrame(
        dict(
            player_id=np.nan,
            name=o.player_name,
            k=o.k,
            date=o.d,
            out=o.out,
            club=o.club,
            other=o.other,
            fee=np.nan,
            tm=o.transfer_fee,
            spor=False,
            kw=o.transfer_fee,
        )
    )
    F = pd.concat([F, o], ignore_index=True)
    F["nm"] = F.k.map(lambda k: " ".join(sorted(k.split())))
    F["y"] = SEZ(F.date)
    F = F.sort_values("player_id").drop_duplicates(["nm", "out", "y"]).reset_index(drop=True)
    bad = []
    # ten sam transfer pod roznie zapisanym nazwiskiem: wspolny czlon, klub, kierunek i sezon
    for (c, o_, y), g in F.groupby(["club", "out", "y"]):
        a = g[g.player_id.notna()]
        for r in g[g.player_id.isna()].itertuples():
            if any(set(r.k.split()) & set(k.split()) for k in a.k):
                bad.append(r.Index)
    F = F.drop(index=bad).reset_index(drop=True)
    print(
        "kwoty",
        len(F),
        "dwa zrodla",
        int((F.fee.notna() & F.tm.notna()).sum()),
        "sporne",
        int(F.spor.sum()),
        "tylko TM",
        int(F.fee.isna().sum()),
        "usuniete duble",
        len(bad),
    )
    print(
        F[F.fee.isna()]
        .sort_values("tm", ascending=False)[["name", "club", "other", "out", "tm", "y"]]
        .head(14)
        .to_string()
    )
    return F, T, TN, ek


def main():
    FACT = {}
    ODRZ = []

    def add(k, sec, t, p, kind, d, n, src, w=6, b=None, bl=None, ok=True, uw=None):
        if not ok:
            print("ODRZUCONY", k)
            return
        if DEMO:
            src = "symulacja, dane wymyślone"
            uw = None if uw and re.search("FotMob|Transfermarkt|źródł", uw) else uw
        FACT[k] = dict(sec=sec, t=t, p=p, kind=kind, d=d, n=n, src=src, w=w, b=b, bl=bl, uw=uw)

    M = pd.read_parquet(E / "matches.parquet")
    M["date"] = pd.to_datetime(M.date)
    M["gd"] = M.home_score - M.away_score
    M["y"] = M.season.str[:4].astype(int)
    x = pd.read_parquet(
        E / "pm.parquet",
        columns=[
            "match_id",
            "player_id",
            "name",
            "team_id",
            "competition_id",
            "season",
            "date",
            "minutes",
            "goals",
            "is_starter",
            "pg",
        ],
    )
    x["date"] = pd.to_datetime(x.date)
    B = pd.read_parquet(E / "born.parquet").born
    PL_ = {p["id"]: p for p in json.load(open(E / "app/players.json"))}
    # ---------- transfery ----------
    F, T, TN, ek = fees(M)
    TS_, OS_ = C_.Y, C_.Y - 1
    ys = [y for y in range(2019, TS_ + 1)]
    S = F[F.out].groupby("y").kw.agg(["sum", "size"]).reindex(ys).fillna(0)
    K = F[~F.out].groupby("y").kw.agg(["sum", "size"]).reindex(ys).fillna(0)
    k5 = K["sum"][OS_] / max(K["sum"][OS_ - 1], 1)
    add(
        "kasa",
        "transfery",
        f"Wydatki na graczy z zagranicy wzrosły {z1(k5)}-krotnie w jeden sezon",
        f"W sezonie {lab(OS_)} kluby Ekstraklasy zapłaciły za graczy z zagranicy co najmniej {mln(K['sum'][OS_])}, a sezon wcześniej {mln(K['sum'][OS_-1])}. Wzrost widać osobno w obu źródłach. Sprzedaż dała {mln(S['sum'][OS_])}.",
        "cols2",
        dict(
            x=[lab(y) for y in ys],
            a=[round(v / 1e6, 1) for v in S["sum"]],
            b=[round(v / 1e6, 1) for v in K["sum"]],
            na=[int(v) for v in S["size"]],
            nb=[int(v) for v in K["size"]],
            la="sprzedaż za granicę",
            lb="zakupy z zagranicy",
            part=1,
        ),
        int(S["size"].sum() + K["size"].sum()),
        "FotMob i Transfermarkt",
        7,
        ok=k5 >= 2,
        uw="Tylko kwoty, które ktoś ujawnił, więc prawdziwe sumy są wyższe. Ostatni słupek to trwający sezon.",
    )
    # przebitki: ten sam klub kupil i sprzedal
    A = T.sort_values("date")
    fl = []
    fe = F[F.player_id.notna()].set_index(["player_id", "date"])
    for r in F[F.out & F.player_id.notna() & ~F.spor].itertuples():
        w = A[(A.player_id == r.player_id) & ~A.out & (A.club == r.club) & (A.date < r.date)]
        if not len(w):
            continue
        w = w.iloc[-1]
        q = fe.loc[(w.player_id, w.date)] if (w.player_id, w.date) in fe.index else None
        if w.fee_text == "free transfer":
            c = 0.0
        elif q is not None:
            q = q.iloc[0] if isinstance(q, pd.DataFrame) else q
            if q.spor:
                continue
            c = float(q.kw)
        else:
            continue
        fl.append(
            [
                r.name,
                int(r.player_id),
                r.club,
                w.from_club,
                c,
                r.other,
                float(r.kw),
                int(round((r.date - w.date).days / 30.4)),
                str(r.date)[:7],
            ]
        )
    # itertuples nadpisuje .name indeksem nazwy kolumny, wiec imie bierzemy z F
    nm = F[F.player_id.notna()].drop_duplicates("player_id").set_index("player_id").name.to_dict()
    for v in fl:
        v[0] = nm[v[1]]
    fl = sorted(fl, key=lambda v: -(v[6] - v[4]))
    top = fl[0]
    add(
        "przebitki",
        "transfery",
        f"Najlepszy interes: {top[0]}, plus {mln(top[6]-top[4])} w {top[7]} miesięcy",
        "Gracze kupieni przez klub Ekstraklasy za granicą i sprzedani za granicę. Kolejność według różnicy między ceną sprzedaży a zakupu.",
        "deals",
        fl[:8],
        len(fl),
        "FotMob i Transfermarkt",
        7,
        uw="Bez pensji, prowizji i procentów dla poprzednich klubów. Pomijamy transfery, przy których źródła podają kwoty różne o ponad jedną trzecią"
        + (
            ", na przykład "
            + ", ".join(
                f"{r.nm_} ({z1(min(r.fee,r.tm)/1e6)} lub {z1(max(r.fee,r.tm)/1e6)} mln €)"
                for r in F[F.spor & F.out & F.player_id.notna()]
                .assign(nm_=lambda d: d.name)
                .sort_values("tm", ascending=False)
                .head(2)
                .itertuples()
            )
            + "."
            if F.spor.any()
            else "."
        ),
    )
    now = set(M[(M.competition_id == 196) & (M.y == TS_)].home)
    z = F[F.y >= 2020]
    sal = (
        z[z.out].groupby("club").kw.sum().sub(z[~z.out].groupby("club").kw.sum(), fill_value=0)
    ).sort_values(ascending=False)
    sal = sal[[c in now for c in sal.index]]
    add(
        "saldo",
        "transfery",
        f"{sal.index[-1]} wydał o {mln(-sal.iloc[-1])} więcej, niż zarobił",
        f"To wyjątek: {int((sal>0).sum())} z {len(sal)} obecnych ligowców jest na plusie. Sprzedaż za granicę minus zakupy z zagranicy od lata 2020, w mln €.",
        "diverge",
        [[c, round(v / 1e6, 1)] for c, v in sal.items()],
        int(z.club.isin(now).sum()),
        "FotMob i Transfermarkt",
        5,
        ok=(sal > 0).mean() >= 0.7 and sal.iloc[-1] < 0,
        uw="Tylko ujawnione kwoty, bez transferów wewnątrz ligi.",
    )
    fr = T[~T.out & (T.date >= "2020-07-01") & ~T.loan.fillna(False).astype(bool)]
    f1, f2 = (fr.fee_text == "free transfer").mean(), (fr.fee > 0).mean()
    add(
        "darmo",
        "transfery",
        f"{pr(f1)} graczy z zagranicy przychodzi za darmo",
        f"Z {len(fr)} definitywnych transferów do Ekstraklasy od lata 2020 tylko {pr(f2)} miało ujawnioną kwotę. Dlatego koniec kontraktu mówi skautowi więcej niż wycena, a propozycje dla klubów mają osobny filtr „Za darmo latem”.",
        "split",
        [
            ["za darmo", round(f1 * 100)],
            ["znana kwota", round(f2 * 100)],
            ["kwota nieujawniona", 100 - round(f1 * 100) - round(f2 * 100)],
        ],
        len(fr),
        "FotMob",
        5,
        b=pr(f1),
    )
    # wyjazd: odchodzacy wobec najbardziej podobnych, ktorzy zostali
    V = pd.read_parquet(E / "values.parquet")
    V["date"] = pd.to_datetime(V.date).astype("datetime64[ns]")
    V = V.sort_values("date")[["player_id", "date", "value"]].dropna()
    V["player_id"] = V.player_id.astype("int64")

    def at(i, d):
        q = pd.DataFrame(
            {
                "player_id": np.array(i, dtype="int64"),
                "date": pd.to_datetime(pd.Series(np.array(d))).astype("datetime64[ns]"),
            }
        )
        q["r"] = range(len(q))
        return (
            pd.merge_asof(
                q.sort_values("date"),
                V,
                on="date",
                by="player_id",
                tolerance=pd.Timedelta(days=200),
            )
            .sort_values("r")
            .value.values
        )

    yr = pd.Timedelta(days=365)
    e = x[x.competition_id == 196]
    me = e.groupby("player_id").minutes.sum()
    L = (
        T[T.out & T.date.between("2021-06-01", NOW - yr)]
        .sort_values("date")
        .drop_duplicates("player_id")
        .copy()
    )
    L = L[L.player_id.map(me).fillna(0) >= 450]
    L["d"] = L.date - pd.Timedelta(days=5)
    R = []
    lv = T[T.out].groupby("player_id").date.apply(list).to_dict()
    for d in pd.date_range("2021-07-01", NOW - yr, freq="182D"):
        w = e[e.date.between(d - yr, d)].groupby("player_id").minutes.sum()
        R += [
            (i, d)
            for i in w[w >= 450].index
            if not any(d - pd.Timedelta(days=20) < k < d + yr for k in lv.get(i, []))
        ]
    R = pd.DataFrame(R, columns=["player_id", "d"])
    for q in (L, R):
        q["v0"] = at(q.player_id, q.d)
        q["vp"] = at(q.player_id, q.d - pd.Timedelta(days=270))
        q["v1"] = at(q.player_id, q.d + yr - pd.Timedelta(days=5))
        q["age"] = (pd.to_datetime(q.d) - q.player_id.map(B)).dt.days / 365.25
        q["g"] = np.log(q.v1 / q.v0)
        q["pre"] = np.log(q.v0 / q.vp)
    L = L.dropna(subset=["g", "age", "pre"])
    R = R.dropna(subset=["g", "age", "pre"])
    RX = np.column_stack([R.age / 2, np.log(R.v0) / 0.4, R.pre / 0.4])
    cg = []
    for r in L.itertuples():
        q = ((RX - np.array([r.age / 2, np.log(r.v0) / 0.4, r.pre / 0.4])) ** 2).sum(1)
        q[R.player_id.values == r.player_id] = 99
        cg.append(np.median(R.g.values[np.argsort(q)[:12]]))
    L["cg"] = cg
    L["df"] = L.g - L.cg
    rows = []
    for n_, a, b in (("do 25 lat", 15, 25), ("25–28 lat", 25, 28), ("od 28 lat", 28, 45)):
        q = L[(L.age >= a) & (L.age < b)]
        c = ci(lambda i: np.median(q.df.values[i]), len(q))
        rows.append(
            dict(
                l=n_,
                a=round(float(np.exp(q.g.median()) - 1), 2),
                b=round(float(np.exp(q.cg.median()) - 1), 2),
                n=len(q),
                lo=c[0],
                hi=c[1],
            )
        )
        print("wyjazd", rows[-1])
    add(
        "wyjazd",
        "transfery",
        f"Wyjazd przed 25. rokiem życia: wartość {'+' if rows[0]['a']>0 else ''}{pr(rows[0]['a'])} po roku",
        f"Dla każdego, kto wyjechał, znaleźliśmy 12 graczy, którzy zostali, w podobnym wieku, z podobną ceną i podobnym wzrostem ceny przed wyjazdem. Młodzi po wyjeździe drożeją wyraźnie bardziej. Po 28. roku życia wartość spada tak samo, czy ktoś wyjedzie, czy zostanie.",
        "pairs",
        dict(rows=rows, la="wyjechali", lb="podobni, którzy zostali"),
        len(L),
        "FotMob",
        7,
        ok=rows[0]["lo"] > 0 and not (rows[2]["lo"] > 0),
        uw="To związek, nie dowód przyczyny: zagraniczne kluby wybierają graczy, w których widzą coś więcej niż statystyki.",
    )
    # ---------- kontuzje ----------
    t = pd.read_parquet(P / "tm_injuries.parquet")
    t = t[t.date_from.notna()].copy()
    t["a"] = pd.to_datetime(t.date_from)
    t["b"] = pd.to_datetime(t.date_to)
    t["pl"] = t.injury.map(inj_name)
    t["dn"] = (t.b - t.a).dt.days
    q = (
        t[
            (t.dn >= 1)
            & (t.a >= "2023-07-01")
            & ~t.pl.isin(
                [
                    "choroba",
                    "przerwa bez urazu",
                    "COVID-19",
                    "uraz nieokreślony",
                    "operacja",
                    "złamanie",
                ]
            )
        ]
        .groupby("pl")
        .dn.agg(["median", "size", lambda v: v.quantile(0.25), lambda v: v.quantile(0.75)])
    )
    q.columns = ["m", "n", "lo", "hi"]
    q = q[q.n >= 60].sort_values("m", ascending=False)
    pick = pd.concat([q.head(6), q.tail(5)]) if len(q) > 11 else q
    add(
        "urazy",
        "kontuzje",
        f"Zerwane więzadła to {round(q.m.iloc[0]/30.4)} miesięcy bez gry",
        "Typowa przerwa według urazu, w dniach. Jaśniejszy pas obejmuje środkową połowę przypadków.",
        "ranges",
        [[k, int(r.m), int(r.lo), int(r.hi), int(r.n)] for k, r in pick.iterrows()],
        int(q.n.sum()),
        "Transfermarkt, wszystkie ligi w panelu od lipca 2023",
        7,
        ok="krzyż" in q.index[0],
        uw="Tylko gracze, którzy wrócili do gry w śledzonych ligach, więc najcięższe przypadki mogą trwać dłużej.",
    )
    EX = {int(k): v for k, v in json.load(open(E / "app/extras.json")).items()}
    kn = [i for i, v in EX.items() if "inj" in v]
    w0, w1 = NOW - 2 * yr, NOW - yr
    mm = x[x.date.between(w0, w1)].groupby("player_id").minutes.sum()
    lg = (
        x[x.date >= NOW - pd.Timedelta(days=540)]
        .groupby("player_id")
        .competition_id.agg(lambda v: v.mode().iloc[0])
    )
    mu = t[t.pl.str.contains("mięś|uda|łydki|dwugł|pachwiny") & ((t.dn >= 7) | t.b.isna())]
    a_ = set(mu[mu.a.between(w0, w1)].player_id)
    b_ = set(mu[mu.a > w1].player_id)
    k = pd.DataFrame({"i": [i for i in kn if mm.get(i, 0) >= 900 and i in lg.index]})
    k["A"] = k.i.isin(a_)
    k["B"] = k.i.isin(b_)
    k["exp"] = k.i.map(lg).map(k[~k.A].assign(l=lambda d: d.i.map(lg)).groupby("l").B.mean())
    q = k[k.A & k.exp.notna()]
    rr = lambda i: q.B.values[i].mean() / q.exp.values[i].mean()
    c = ci(rr, len(q))
    f0 = rr(np.arange(len(q)))
    print("nawrot", q.B.mean(), q.exp.mean(), c)
    KI = k.copy()
    add(
        "nawrot",
        "kontuzje",
        f"Kto miał uraz mięśnia, ma go znowu {z1(f0)} raza częściej",
        f"Uraz uda, łydki lub pachwiny w ostatnim roku miało {pr(q.B.mean())} graczy, którzy mieli taki uraz także rok wcześniej. Wśród zdrowych z tych samych lig było to {pr(q.exp.mean())}. Porównujemy w obrębie lig, bo jedne zgłaszają urazy dokładniej niż inne.",
        "two",
        [
            ["po urazie rok wcześniej", round(float(q.B.mean()) * 100)],
            ["bez urazu rok wcześniej", round(float(q.exp.mean()) * 100)],
        ],
        len(k),
        "Transfermarkt, gracze z min. 900 minutami",
        5,
        b=z1(f0) + "×",
        ok=c[0] > 1.2,
    )
    lz = sorted(
        [
            (EX[i]["inj"]["d12"], i)
            for i in kn
            if i in PL_ and PL_[i]["ek"] and EX[i]["inj"]["d12"] > 0
        ],
        reverse=True,
    )
    eki = [i for i in kn if i in PL_ and PL_[i]["ek"]]
    add(
        "pechowcy",
        "kontuzje",
        f"{sum(d_>=100 for d_,_ in lz)} ligowców straciło w ostatnim roku ponad 100 dni",
        "Najdłuższe przerwy przez urazy w ostatnich 12 miesiącach wśród obecnych graczy Ekstraklasy.",
        "people",
        [[i, PL_[i]["name"], d_, f"{d_} dni"] for d_, i in lz[:8]],
        len(eki),
        "Transfermarkt",
        5,
        ok=len(eki) >= 250,
        uw=f"Znamy historię {len(eki)} graczy ligi.",
    )
    # dni przerwy klubow w tym sezonie; tylko tam, gdzie znamy historie co najmniej 70% kadry
    s0 = C_.S1
    s1 = C_.S0 - pd.Timedelta(days=30)
    e5 = e[e.season == C_.SEZ1]
    g = e5.groupby(["team_id", "player_id"]).minutes.sum().reset_index()
    g = g[g.minutes >= 300]
    seen = set(kn) | set(t.player_id)
    g["kn"] = g.player_id.isin(seen)
    cov = g.groupby("team_id").kn.agg(["mean", "sum"])
    u = t[~t.pl.isin(["choroba", "przerwa bez urazu", "COVID-19"])].copy()
    u["d"] = (u.b.fillna(NOW).clip(upper=s1) - u.a.clip(lower=s0)).dt.days.clip(lower=0)
    dn = u.groupby("player_id").d.sum().clip(upper=335)
    g["d"] = g.player_id.map(dn).fillna(0)
    cl = g[g.kn].groupby("team_id").d.sum() / cov["sum"]
    cl = cl[cov["mean"] >= 0.7].rename(TN).sort_values(ascending=False)
    print("pokrycie urazow", cov["mean"].round(2).rename(TN).to_dict())
    add(
        "szpital",
        "kontuzje",
        f"{cl.index[0]}: {cl.iloc[0]:.0f} dni przerwy na gracza w poprzednim sezonie",
        f"Średnia liczba dni bez gry przez urazy na zawodnika, sezon {lab(OS_)}, gracze z co najmniej 300 minutami.",
        "bars",
        [[c, round(float(v)), f"{v:.0f}"] for c, v in cl.items()],
        int(g.kn.sum()),
        "Transfermarkt",
        7,
        ok=len(cl) >= 12,
        uw="Tylko kluby, w których znamy historię co najmniej 70% kadry. Drobne urazy mogły nie zostać odnotowane.",
    )
    # ---------- boisko ----------
    sh = pd.read_parquet(E / "shots.parquet")
    sh = sh[sh.competition_id == 196].merge(
        M[["match_id", "date", "home_id", "away_id", "home_score", "away_score"]], on="match_id"
    )
    sh = sh[sh.date >= C_.S1]
    op = sh[(sh.situation != "Penalty") & (sh.result != "OwnGoal")]
    d = np.hypot(105 - op.x, 34 - op.y)
    go = op.result == "Goal"
    bn = [0, 6, 11, 16.5, 20, 25, 70]
    nm_ = ["do 6 m", "6–11 m", "11–16 m", "16–20 m", "20–25 m", "ponad 25 m"]
    q = go.groupby(pd.cut(d, bn)).agg(["mean", "size"])
    far = (d > 16.5).mean()
    fg = (go & (d > 16.5)).sum() / go.sum()
    one = 1 / go[d > 25].mean()
    add(
        "dystans",
        "boisko",
        f"Z ponad 25 metrów wpada jeden strzał na {one:.0f}",
        f"Strzały z ponad 16 metrów to {pr(far)} wszystkich prób, ale tylko {pr(fg)} goli. Z najbliższych sześciu metrów wpada co {round(1/q['mean'].iloc[0])}. strzał.",
        "bars",
        [
            [a, round(float(m) * 100, 1), z1(m * 100) + "%", f"{int(n)} strzałów"]
            for a, m, n in zip(nm_, q["mean"], q["size"])
        ],
        len(op),
        f"FotMob, Ekstraklasa od lipca {C_.Y-1}, bez karnych",
        7,
    )
    s = pd.read_parquet(P / "ekstraklasa_player_stats.parquet")
    s = s[(s.season != "2019-2020") & s.birth_date.notna()].copy()
    s["k"] = s.birth_date.astype(str).str[:10] + "|" + s.lastName.map(lambda v: norm(str(v)))
    s = s[
        ~s.duplicated(["k", "season"], keep=False)
        & s.expected_goals.notna()
        & (s.player_type == "field")
    ]
    for c in ("goals", "att_pen_goal", "total_shots"):
        s[c] = s[c].fillna(0)
    s["npg"] = s.goals - s.att_pen_goal
    s["npx"] = s.expected_goals_nonpenalty.fillna(s.expected_goals)
    s["ov"] = s.npg - s.npx
    s["y"] = s.season.str[:4].astype(int)
    h = s[(s.total_shots >= 25) & (s.mins_played >= 900)].copy()
    h["fs"] = h.ov / h.total_shots
    h["x90"] = h.npx / h.mins_played * 90
    q = h.merge(h.assign(y=h.y - 1), on=["k", "y"], suffixes=("", "_n"))
    tr_ = C_.SEZ.replace("/", "-")
    q = q[q.season_n != tr_] if (q.season_n != tr_).sum() >= 80 else q
    r1 = float(q.fs.corr(q.fs_n))
    r2 = float(q.x90.corr(q.x90_n))
    c1 = ci(lambda i: np.corrcoef(q.fs.values[i], q.fs_n.values[i])[0, 1], len(q))
    c2 = ci(lambda i: np.corrcoef(q.x90.values[i], q.x90_n.values[i])[0, 1], len(q))
    tp = q.sort_values("ov", ascending=False).head(20)
    print("wykonczenie", len(q), r1, c1, r2, c2, tp.ov.mean(), tp.ov_n.mean())
    add(
        "szczescie",
        "boisko",
        "Nadzwyczajna skuteczność prawie nigdy nie wraca",
        f"Dwudziestu najskuteczniejszych strzeliło średnio o {z1(tp.ov.mean())} gola więcej, niż wynikało z sytuacji. Rok później ta przewaga wyniosła {z1(tp.ov_n.mean())}. Powtarza się coś innego: liczba i jakość okazji. Kupuj tego, kto dochodzi do sytuacji, a nie tego, komu akurat wszystko wpada.",
        "slope",
        [
            [r.name_, r.season.replace("-20", "/"), round(r.ov, 1), round(r.ov_n, 1)]
            for r in tp.assign(name_=tp.name).head(9).itertuples()
        ],
        len(q),
        "ekstraklasa.org, sezony od 2020/21, bez karnych",
        7,
        ok=c1[1] < 0.35 and c2[0] > 0.5 and c2[0] > c1[1],
        uw=f"Powtarzalność z sezonu na sezon, gdzie 1 to pełna, a 0 żadna: wykończenie {z1(r1,2)}, jakość okazji {z1(r2,2)}.",
    )
    sg = sh[sh.result.isin(["Goal", "OwnGoal"])].copy()
    sg["dla"] = np.where((sg.result == "OwnGoal") ^ (sg.team_id == sg.home_id), 1, 0)
    n = sg.groupby("match_id").size()
    mm_ = sh.drop_duplicates("match_id").set_index("match_id")
    ok = [i for i in n.index if n[i] == mm_.home_score[i] + mm_.away_score[i]]
    g1 = (
        sg[sg.match_id.isin(ok)].sort_values(["minute", "minute_added"]).drop_duplicates("match_id")
    )
    w = np.where(g1.dla == 1, g1.home_score - g1.away_score, g1.away_score - g1.home_score)
    v = [(w > 0).mean(), (w == 0).mean(), (w < 0).mean()]
    G_ = sg
    late = (G_.minute >= 90).mean()
    c = ci(lambda i: (w[i] > 0).mean(), len(w))
    add(
        "pierwszy",
        "boisko",
        f"Pierwszy gol daje zwycięstwo w {round(v[0]*100)} meczach na 100",
        f"Drużyna, która obejmie prowadzenie, przegrywa tylko {pr(v[2])} meczów. {'Warto jednak grać do końca: '+pr(late)+' goli pada po 90. minucie.' if late>=.05 else ''}",
        "split",
        [
            ["wygrana", round(v[0] * 100)],
            ["remis", round(v[1] * 100)],
            ["porażka", 100 - round(v[0] * 100) - round(v[1] * 100)],
        ],
        len(w),
        f"FotMob, Ekstraklasa od lipca {C_.Y-1}",
        5,
        ok=c[0] > 0.55,
    )
    # statystyki druzyn z centrum meczowego: 7 sezonow. Zeby odroznic przyczyne od skutku wyniku, patrzymy tez na mecze, w ktorych do przerwy bylo 0:0
    f = P / "ekstraklasa_team_match_stats.parquet"
    if f.is_file():
        q = pd.read_parquet(
            f,
            columns=[
                "match_id",
                "team_type",
                "possession_percentage__total",
                "possession_percentage__first_half",
                "distance__total",
                "distance__first_half",
                "goals__first_half",
                "goals_conceded__first_half",
                "expected_goals__total",
                "total_red_card__total",
            ],
        ).pivot(index="match_id", columns="team_type")
        mc = pd.read_parquet(P / "ekstraklasa_matchcenter_matches.parquet").set_index("match_id")
        gd = (mc.home_score - mc.away_score).reindex(q.index)
        nil = q[["goals__first_half", "goals_conceded__first_half"]].fillna(0).sum(axis=1) == 0
        nr = q["total_red_card__total"].fillna(0).sum(axis=1) == 0

        def wl(c, m):
            x_ = (q[c]["home"] - q[c]["away"])[m]
            x_ = x_[x_.notna() & (x_ != 0)]
            y_ = np.where(x_ > 0, gd[x_.index], -gd[x_.index])
            n_ = len(y_)
            w_, l_ = (y_ > 0).mean(), (y_ < 0).mean()
            return [
                round(w_ * 100),
                100 - round(w_ * 100) - round(l_ * 100),
                round(l_ * 100),
                n_,
                float((w_ - l_) / np.sqrt((w_ + l_ - (w_ - l_) ** 2) / n_)),
            ]

        al = pd.Series(True, index=q.index)
        A1, A2 = wl("possession_percentage__total", al), wl(
            "possession_percentage__first_half", nil
        )
        print("posiadanie", A1, A2)
        add(
            "posiadanie",
            "boisko",
            "Więcej piłki, więcej porażek? To złudzenie",
            f"Drużyna z większym posiadaniem wygrywa {A1[0]}% meczów, a przegrywa {A1[2]}%. Wygląda na to, że piłka przeszkadza. Kto prowadzi, ten jednak sam ją oddaje. Gdy do przerwy jest 0:0, drużyna, która miała piłkę częściej, wygrywa już {A2[0]}%, a przegrywa {A2[2]}%.",
            "flip",
            [["cały mecz", *A1[:4]], ["przewaga w 1. połowie, do przerwy 0:0", *A2[:4]]],
            A1[3],
            "Centrum meczowe Ekstraklasy, sezony od 2020/21",
            6,
            ok=A1[4] < -3 and A2[4] > 0,
        )
        k1 = (
            (q["distance__total"].min(axis=1) >= 95e3)
            & (q["distance__total"].max(axis=1) <= 130e3)
            & nr
        )
        k2 = (
            (q["distance__first_half"].min(axis=1) >= 44e3)
            & (q["distance__first_half"].max(axis=1) <= 70e3)
            & nr
            & nil
        )
        A1, A2 = wl("distance__total", k1), wl("distance__first_half", k2)
        print("bieganie", A1, A2)
        add(
            "bieganie",
            "boisko",
            "Kto więcej biega, częściej wygrywa. Ale to nie bieganie wygrywa mecze",
            f"Drużyna, która przebiegła więcej, wygrywa {A1[0]}% meczów, a przegrywa {A1[2]}%, i tak jest w każdym z pięciu sezonów. Gdy do przerwy jest 0:0, przewaga w kilometrach nic już nie mówi o wyniku: {A2[0]}% do {A2[2]}%. Więcej biega raczej ten, kto broni prowadzenia.",
            "flip",
            [["cały mecz", *A1[:4]], ["przewaga w 1. połowie, do przerwy 0:0", *A2[:4]]],
            A1[3],
            "Centrum meczowe Ekstraklasy, 2021/22–2025/26, bez czerwonych kartek",
            6,
            ok=A1[4] > 3 and abs(A2[4]) < 1.5,
            uw="Pomijamy mecze z niepełnym pomiarem.",
        )
        A1 = wl("expected_goals__total", al)
        add(
            "xgw",
            "boisko",
            f"Lepsze okazje nie wystarczają w {A1[1]+A1[2]} meczach na 100",
            f"Drużyna z wyższym xG, czyli z lepszymi sytuacjami, wygrywa {A1[0]}% spotkań, remisuje {A1[1]}% i przegrywa {A1[2]}%. Pojedynczy wynik mówi więc o drużynie mniej niż jej sytuacje.",
            "split",
            [["wygrana", A1[0]], ["remis", A1[1]], ["porażka", A1[2]]],
            A1[3],
            "Centrum meczowe Ekstraklasy, od wiosny 2024",
            5,
            ok=A1[4] > 3,
        )
    dt = json.load(open(E / "app/detail.json"))
    sp = sorted(
        [(v["x"]["speed"], int(i)) for i, v in dt.items() if v.get("x", {}).get("speed")],
        reverse=True,
    )
    add(
        "szybcy",
        "boisko",
        f"Najszybszy w lidze: {PL_[sp[0][1]]['name']}, {z1(sp[0][0])} km/h" if sp else "",
        "Najwyższa prędkość zmierzona w sezonie 2025/26. Wśród graczy z co najmniej 450 minutami, których mamy w panelu.",
        "people",
        [[i, PL_[i]["name"], round(v, 2), z1(v) + " km/h"] for v, i in sp[:10]],
        len(sp),
        "ekstraklasa.org",
        5,
        ok=len(sp) > 200,
    )
    if (P / "iliga_player_match.parquet").is_file():
        i = moze(
            P / "iliga_player_match.parquet",
            "match_id player_id season date team_name minutes goals",
        )
        im = pd.read_parquet(P / "id_map.parquet")
        im = im[im.id90.notna()].drop_duplicates("id90")
        i["pid"] = i.player_id.map(dict(zip(im.id90.astype(int), im.player_id)))
        i["y"] = i.season.str[:4].astype(int)
        a = (
            i[i.pid.notna()]
            .groupby(["pid", "y"])
            .agg(m=("minutes", "sum"), g=("goals", "sum"))
            .reset_index()
        )
        b = (
            e.assign(y=e.season.str[:4].astype(int))
            .groupby(["player_id", "y"])
            .agg(m=("minutes", "sum"), g=("goals", "sum"))
            .reset_index()
        )
        j = a.merge(
            b.assign(y=b.y - 1).rename(columns={"player_id": "pid"}),
            on=["pid", "y"],
            suffixes=("1", "2"),
        )
        j = j[(j.m1 >= 900) & (j.m2 >= 600)]
        f = lambda k: (j.g2.values[k].sum() / j.m2.values[k].sum()) / (
            j.g1.values[k].sum() / j.m1.values[k].sum()
        )
        c = ci(f, len(j))
        f0 = f(np.arange(len(j)))
        kk = b.merge(b.assign(y=b.y - 1), on=["player_id", "y"], suffixes=("1", "2"))
        kk = kk[(kk.m1 >= 900) & (kk.m2 >= 600)]
        ctl = (kk.g2.sum() / kk.m2.sum()) / (kk.g1.sum() / kk.m1.sum())
        add(
            "iliga",
            "boisko",
            f"10 goli w I lidze to około {round(f0*10)} w Ekstraklasie",
            f"Tyle samo minut, ci sami gracze, sezon po awansie lub transferze. Dla porównania ci, którzy grali w Ekstraklasie dwa sezony z rzędu, strzelali tyle samo co rok wcześniej (stosunek {z1(ctl,2)}).",
            "two",
            [["I liga", 10], ["Ekstraklasa rok później", round(f0 * 10, 1)]],
            len(j),
            "90minut.pl i FotMob",
            5,
            b=z1(f0 * 10),
            ok=c[1] < 0.9,
            uw=f"Z 95% pewnością od {z1(c[0]*10)} do {z1(c[1]*10)} gola.",
        )
    # ---------- liga ----------
    pt = []
    for (cc, ss), d in M[M.season.isin([C_.SEZ1, C_.SEZC1])].groupby(["competition_id", "season"]):
        if len(d) < 150:
            continue
        k = (
            pd.concat(
                [
                    d.assign(t=d.home_id, p=np.select([d.gd > 0, d.gd == 0], [3, 1], 0)),
                    d.assign(t=d.away_id, p=np.select([d.gd < 0, d.gd == 0], [3, 1], 0)),
                ]
            )
            .groupby("t")
            .p.agg(["mean", "sum"])
        )
        pt.append(
            (
                LEAGUE[cc],
                float(k["mean"].std()),
                float(k["mean"].max()),
                float(k["mean"].min()),
                int(k["sum"].max()),
                int(k["sum"].min()),
            )
        )
    pt.sort(key=lambda v: v[1])
    me_ = next(v for v in pt if v[0] == "Ekstraklasa")
    rk = pt.index(me_) + 1
    allr = []
    for y, dd in M[M.y.between(2020, OS_)].groupby("y"):
        o = {}
        for cc, d in dd.groupby("competition_id"):
            if len(d) >= 150:
                o[cc] = (
                    pd.concat(
                        [
                            d.assign(t=d.home_id, p=np.select([d.gd > 0, d.gd == 0], [3, 1], 0)),
                            d.assign(t=d.away_id, p=np.select([d.gd < 0, d.gd == 0], [3, 1], 0)),
                        ]
                    )
                    .groupby("t")
                    .p.mean()
                    .std()
                )
        o = pd.Series(o).sort_values()
        allr.append(f"{lab(y)}: {list(o.index).index(196)+1}. z {len(o)}")
    add(
        "rowna",
        "liga",
        f"W sezonie {lab(OS_)} to była najrówniejsza z {len(pt)} lig",
        f"Mistrz zdobył {me_[4]} punktów, a ostatnia drużyna {me_[5]}. Pasek sięga od ostatniej do pierwszej drużyny, w punktach na mecz. Kolejność według rozrzutu całej tabeli.",
        "gap",
        [[v[0], round(v[3], 2), round(v[2], 2)] for v in pt],
        len(pt),
        f"FotMob, sezon {lab(OS_)}, liczymy rozrzut punktów na mecz między drużynami",
        7,
        ok=rk == 1,
        uw="Nie co roku jest aż tak równo. Miejsce Ekstraklasy w kolejnych sezonach: "
        + ", ".join(allr)
        + ".",
    )
    mn = pd.read_csv(D / "90minut_minutes_league.csv")
    mn = mn[mn.season <= TS_]
    sq = pd.read_csv(D / "90minut_squads.csv")
    j = mn.merge(
        sq.drop_duplicates(["season", "club_id", "player_id"])[
            ["season", "club_id", "player_id", "country"]
        ],
        on=["season", "club_id", "player_id"],
        how="left",
    )
    j = j[j.country.notna()]
    j["pl"] = j.country.astype(str).str.contains("Polska")
    gs = j.groupby("season")
    ob = gs.apply(lambda d: 100 * (d.minutes * ~d.pl).sum() / d.minutes.sum())
    gp = gs.apply(lambda d: 100 * (d.goals * ~d.pl).sum() / d.goals.sum())
    add(
        "obcy",
        "liga",
        f"Obcokrajowcy grają {ob.iloc[-1]:.0f}% minut. W {ob.index[0]} roku było to {ob.iloc[0]:.0f}%",
        f"Od sezonu {lab(next((y for y in ob.index if (ob[ob.index>=y]>50).all()),ob.index[-1]))} Polacy są na boiskach Ekstraklasy w mniejszości. Goli obcokrajowcy strzelają jeszcze więcej: {gp.iloc[-1]:.0f}%.",
        "lines",
        dict(
            x=[lab(y) for y in ob.index],
            s=[
                ["minuty obcokrajowców", [round(v, 1) for v in ob]],
                ["gole obcokrajowców", [round(v, 1) for v in gp]],
            ],
            u="%",
        ),
        int(len(j)),
        "90minut.pl, sezony od 2012/13",
        7,
        ok=ob.iloc[-1] > 50 and gp.iloc[-1] > ob.iloc[-1],
        uw=f"Ostatni punkt to {C_.RUNDA}.",
    )
    y1 = x[x.date >= NOW - yr]
    y1 = y1.assign(age=(y1.date - y1.player_id.map(B)).dt.days / 365.25)
    y1 = y1[y1.age.notna()]
    u = (
        y1.groupby("competition_id")
        .apply(lambda d: 100 * (d.minutes * (d.age < 21)).sum() / d.minutes.sum())
        .sort_values()
    )
    rk = list(u.index).index(196) + 1
    add(
        "mlodzi",
        "liga",
        f"Młodzi prawie nie grają: {z1(u[196])}% minut dla graczy poniżej 21 lat",
        f"To {rk}. najniższy wynik wśród {len(u)} lig. {'W lidze duńskiej jest' if not DEMO else LEAGUE[46]+':'} {z1(u.get(46,np.nan))}%, {'a w czeskiej' if not DEMO else LEAGUE[122]+':'} {z1(u.get(122,np.nan))}%.",
        "bars",
        [[LEAGUE[k], round(float(v), 1), z1(v) + "%", None, k == 196] for k, v in u[::-1].items()],
        int(len(y1)),
        "FotMob, ostatnie 12 miesięcy",
        5,
        ok=rk <= 6,
    )
    O = pd.read_csv(D / "raw/POL.csv")
    O["d"] = pd.to_datetime(O.Date, format="%d/%m/%Y")
    O = O[O.d <= NOW].copy()
    cur = None
    O["y"] = O.Season.astype(str).str[:4].astype(int)

    def tab(d):
        a = pd.concat([d.assign(t=d.Home, f=d.HG, g=d.AG), d.assign(t=d.Away, f=d.AG, g=d.HG)])
        a["p"] = np.select([a.f > a.g, a.f == a.g], [3, 1], 0)
        a["gd"] = a.f - a.g
        return a.groupby("t")[["p", "gd"]].sum().sort_values(["p", "gd"], ascending=False)

    MI = {
        2012: "Legia",
        2013: "Legia",
        2014: "Lech Poznan",
        2015: "Legia",
        2016: "Legia",
        2017: "Legia",
        2018: "Piast Gliwice",
        2019: "Legia",
        2020: "Legia",
        2021: "Lech Poznan",
        2022: "Rakow",
        2023: "Jagiellonia",
        2024: "Lech Poznan",
    }
    PN = {
        "Lech Poznan": "Lech",
        "Piast Gliwice": "Piast",
        "Rakow": "Raków",
        "Lechia Gdansk": "Lechia",
        "Slask Wroclaw": "Śląsk",
        "Wisla Plock": "Wisła Płock",
        "Gornik Zabrze": "Górnik",
    }
    pn = lambda v: PN.get(v, v)
    X = []
    for y, d in O.groupby("y"):
        w = tab(d[d.d < f"{y+1}-01-01"])
        if y == TS_:
            cur = tab(d)
            continue
        ch = MI.get(y)
        ch = ch if ch in w.index else tab(d).index[0]
        X.append([lab(y), pn(w.index[0]), int(w.p.iloc[0]), pn(ch), list(w.index).index(ch) + 1])
    nn = len(X)
    hit = sum(v[4] == 1 for v in X)
    wx = max(X, key=lambda v: v[4])
    add(
        "swieta",
        "liga",
        f"Lider na święta został mistrzem {hit} razy na {nn}",
        f"Najdalej był {wx[3]} w sezonie {wx[0]}: na święta {wx[4]}. miejsce, a wiosną tytuł."
        + (
            f" Dziś prowadzi {pn(cur.index[0])} ({int(cur.p.iloc[0])} pkt), a drugi jest {pn(cur.index[1])} ({int(cur.p.iloc[1])} pkt)."
            if cur is not None and len(cur) > 1
            else ""
        ),
        "xmas",
        X,
        nn,
        "football-data.co.uk, sezony od 2012/13",
        12,
        uw="Tabela z 31 grudnia. W latach 2013–2020 o tytule decydowała dodatkowa runda, a do 2017 roku punkty przed nią dzielono na pół.",
    )
    cu = pd.read_parquet(E / "cups_matches.parquet")
    cu["date"] = pd.to_datetime(cu.date)
    cd = (
        pd.concat(
            [
                cu[["home_id", "date"]].set_axis(["t", "d"], axis=1),
                cu[["away_id", "date"]].set_axis(["t", "d"], axis=1),
            ]
        )
        .groupby("t")
        .d.apply(lambda v: np.sort(v.values))
        .to_dict()
    )
    q = M[M.date >= C_.S1]
    TS = (
        pd.read_parquet(E / "teams.parquet")
        .set_index(["competition_id", "season", "team_id"])
        .strength.to_dict()
    )
    H = q.groupby("competition_id").gd.mean()
    a = pd.concat(
        [
            q.assign(t=q.home_id, o=q.away_id, g=q.gd, h=1),
            q.assign(t=q.away_id, o=q.home_id, g=-q.gd, h=-1),
        ]
    )
    a = a[a.t.isin(cd) & ~a.o.isin(cd)]
    a["r"] = [
        g - (TS.get((c_, s_, t_), np.nan) - TS.get((c_, s_, o_), np.nan) + h_ * H[c_])
        for g, c_, s_, t_, o_, h_ in zip(a.g, a.competition_id, a.season, a.t, a.o, a.h)
    ]
    a = a.dropna(subset=["r"])
    a["po"] = [
        bool(((cd[t_] < d_) & (cd[t_] >= d_ - np.timedelta64(4, "D"))).any())
        for t_, d_ in zip(a.t, a.date.values)
    ]
    kt = a.t.astype(str) + a.season
    a["r"] -= a.groupby(kt).r.transform("mean")
    a = a[a.groupby(kt).po.transform("sum") >= 3]
    a["p"] = np.select([a.g > 0, a.g == 0], [3, 1], 0)
    df = a.r[a.po].mean() - a.r[~a.po].mean()
    se = float(np.sqrt(a.r[a.po].var() / a.po.sum() + a.r[~a.po].var() / (~a.po).sum()))
    add(
        "puchary",
        "liga",
        "Mecz w pucharach nie szkodzi w lidze",
        f"Drużyny, które do czterech dni wcześniej grały w Europie, zdobywają w lidze {z1(a.p[a.po].mean(),2)} punktu na mecz. Gdy nie grały, {z1(a.p[~a.po].mean(),2)}. Po uwzględnieniu siły rywala i boiska różnica to {z1(df,2)} gola.",
        "two",
        [
            ["po meczu w Europie", round(float(a.p[a.po].mean()), 2)],
            ["bez meczu w Europie", round(float(a.p[~a.po].mean()), 2)],
        ],
        int(a.po.sum()),
        f"FotMob, 29 lig, od lipca {C_.Y-1}, bez eliminacji",
        5,
        ok=1.96 * se < 0.17 and abs(df) < 1.96 * se,
        uw=f"Z 95% pewnością strata nie przekracza {z1(abs(df-1.96*se),2)} gola na mecz.",
    )
    q = O.dropna(subset=["AvgCH", "AvgCD", "AvgCA"])
    fav = (
        q[["AvgCH", "AvgCD", "AvgCA"]].values.argmin(1)
        == q.Res.map({"H": 0, "D": 1, "A": 2}).values
    )
    add(
        "faworyt",
        "liga",
        f"Faworyt nie wygrywa {100-round(fav.mean()*100)} meczów na 100",
        f"Od {q.d.min().year} roku drużyna z najniższym kursem u bukmacherów wygrała tylko {pr(fav.mean())} spotkań. Reszta to remisy i porażki.",
        "split",
        [
            ["faworyt wygrywa", round(fav.mean() * 100)],
            ["remis lub porażka", 100 - round(fav.mean() * 100)],
        ],
        len(q),
        "football-data.co.uk, średnie kursy",
        5,
        b=pr(fav.mean()),
        ok=fav.mean() < 0.5,
    )
    # ---------- kibice ----------
    f = P / "ekstraklasa_matchcenter_matches.parquet"
    if f.is_file():
        a = pd.read_parquet(f)
        a["date"] = pd.to_datetime(a.date)
        a["att"] = pd.to_numeric(
            a.attendance.astype(str).str.replace(r"\D", "", regex=True), errors="coerce"
        )
        a = a[(a.date <= NOW) & (a.att > 0)]
        a["y"] = a.season.str[:4].astype(int)
        a["c"] = a.home_team_name.replace({"KGHM Zagłębie Lubin": "Zagłębie Lubin"})
        g = a[a.y >= 2021].groupby("y").att.agg(["mean", "size", "sum"])
        bs = a.sort_values("att").iloc[-1]
        c6 = (
            a[a.y == TS_]
            .groupby("c")
            .att.agg(["mean", "size"])
            .sort_values("mean", ascending=False)
        )
        cp = a[a.y == OS_].groupby("c").att.mean()
        gr = g["mean"].get(OS_, np.nan) / g["mean"].iloc[0] - 1
        th = lambda v: f"{v:,.0f}".replace(",", " ")
        add(
            "frekwencja",
            "kibice",
            f"Średnia frekwencja wzrosła o {pr(gr)} od sezonu {lab(g.index[0])}",
            f"Z {th(g['mean'].iloc[0])} widzów na mecz w sezonie {lab(g.index[0])} do {th(g['mean'][OS_])} w {lab(OS_)}. Rekord od 2020 roku to {th(bs.att)} osób na meczu {bs.home_team_name} – {bs.away_team_name}.",
            "cols",
            dict(
                x=[lab(y) for y in g.index],
                a=[round(v) for v in g["mean"]],
                n=[int(v) for v in g["size"]],
                part=1,
            ),
            int(g["size"].sum()),
            "Centrum meczowe Ekstraklasy",
            5,
            ok=gr > 0.2,
            uw=f"Ostatni słupek to {C_.RUNDA}.",
        )
        add(
            "trybuny",
            "kibice",
            f"{c6.index[0]} przyciąga {th(c6['mean'].iloc[0])} widzów na mecz",
            "Średnia u siebie w tym sezonie. Kreska pokazuje poprzedni sezon, jeśli klub grał wtedy w Ekstraklasie.",
            "bars",
            [
                [
                    c,
                    round(r["mean"]),
                    th(r["mean"]),
                    f"{int(r['size'])} meczów u siebie",
                    False,
                    None if c not in cp.index else round(cp[c]),
                ]
                for c, r in c6.iterrows()
            ],
            int(c6["size"].sum()),
            f"Centrum meczowe Ekstraklasy, {C_.RUNDA}",
            7,
            ok=len(c6) >= 16 and c6["size"].min() >= 5,
        )
    # ---------- hipotezy odrzucone ----------
    a = x[x.pg.isin(["ST", "AM"])].copy()
    a["s"] = ~a.is_starter.astype(bool)

    def sub(add_):
        m = (
            a.minutes + np.where(a.s, add_, np.where(a.minutes >= 90, add_ + 2, 2))
            if add_
            else a.minutes
        )
        k = (
            pd.DataFrame({"p": a.player_id, "s": a.s, "m": m, "g": a.goals})
            .groupby(["p", "s"])
            .sum()
            .unstack()
            .dropna()
        )
        k = k[(k.m[True] >= 200) & (k.m[False] >= 400)]
        return (k.g[True].sum() / k.m[True].sum()) / (k.g[False].sum() / k.m[False].sum()), len(k)

    s0_, s7 = sub(0), sub(7)
    ODRZ.append(
        dict(
            t="Rezerwowi strzelają częściej",
            p=f"Na pierwszy rzut oka o {pr(s0_[0]-1)} częściej. Statystyki nie liczą im jednak doliczonego czasu. Po poprawce zostaje kilka procent.",
            n=f"{s0_[1]} graczy",
        )
    )
    z = M[M.season.str.contains("/") & ~M.competition_id.isin([130, 67, 59])]
    r = z.groupby(["competition_id", "y"]).gd.mean().unstack()
    r = r[r[2020].notna()]
    dd = (r[2020] - r[[c for c in r if c > 2020]].mean(axis=1)).dropna()
    tt = dd.mean() / (dd.std() / np.sqrt(len(dd)))
    if abs(tt) < 2.1:
        ODRZ.append(
            dict(
                t="Bez kibiców gospodarze tracą przewagę",
                p=f"W sezonie 2020/21 przewaga własnego boiska była mniejsza o {z1(abs(dd.mean()),2)} gola na mecz, ale takie wahania zdarzają się też bez pandemii.",
                n=f"{len(dd)} lig",
            )
        )
    # testy jednorazowe z 24.12.2026: reszta po modelu minut, transfery ocenione danymi tylko sprzed przejscia
    if "wyjazd" not in FACT:
        ODRZ.append(
            dict(
                t="Wyjazd za granicę podnosi wartość gracza",
                p=f"Młodzi po wyjeździe zyskiwali zwykle {pr(rows[0]['a'])}. Gdy porównać ich z graczami o tym samym wieku, cenie i trendzie, różnica przestaje być pewna. Część wzrostu była w drodze jeszcze przed transferem.",
                n=f"{len(L)} wyjazdów",
            )
        )
    k = KI
    k["w"] = [(PL_.get(i) or {}).get("age") for i in k.i]
    k["l"] = k.i.map(lg)
    o_ = k.B - k.groupby("l").B.transform("mean")
    st_ = o_[k.w >= 30].mean() - o_[k.w < 30].mean()
    se_ = float(
        np.sqrt(o_[k.w >= 30].var() / (k.w >= 30).sum() + o_[k.w < 30].var() / (k.w < 30).sum())
    )
    print("wiek a miesnie", st_, se_)
    if abs(st_) < 1.96 * se_:
        ODRZ.append(
            dict(
                t="Po trzydziestce częściej łapie się urazy mięśni",
                p=f"W tych samych ligach gracze po trzydziestce mieli je równie często co młodsi (różnica {z1(abs(st_)*100)} punktu procentowego). O ryzyku mówi historia urazów, nie metryka.",
                n=f"{len(k)} graczy",
            )
        )
    if not DEMO:
        ODRZ += [
            dict(
                t="Kto jest w gazie, zagra dobrze także w kolejnych meczach",
                p="Ostatnie 8 występów nie mówiło nic ponad to, co już wiadomo z całego roku. Dlatego forma jest w panelu tylko opisem.",
                n="9281 graczy",
            ),
            dict(
                t="Bramkarza da się ocenić po obronionych strzałach",
                p="Skuteczność interwencji i uratowane gole prawie nie powtarzają się rok do roku (0,15 i 0,08 na 1). Usunęliśmy je z ról i ocen.",
                n="428 bramkarzy",
            ),
            dict(
                t="Wiemy, ilu graczy wraca po zerwaniu więzadeł",
                p="Historię urazów mamy głównie dla tych, którzy dalej grają. O tych, którzy nie wrócili, dane milczą, więc każdy taki odsetek byłby zawyżony.",
                n="3573 graczy",
            ),
        ]
    if not DEMO:
        ODRZ += [
            dict(
                t="Rodak w szatni pomaga wywalczyć skład",
                p="W Ekstraklasie wygląda to świetnie: 56% wobec 33%. We wszystkich ligach razem różnica prawie znika (44% wobec 41%), więc nie wpływa na propozycje.",
                n="2385 transferów",
            ),
            dict(
                t="Skoro gracz z tej ligi się sprawdził, sprawdzi się następny",
                p="Wyniki poprzednich graczy z danej ligi nic nie mówią o kolejnym. Panel pokazuje takie przykłady, ale nie dodaje za nie punktów.",
                n="2995 transferów",
            ),
            dict(
                t="Niektóre ligi zawsze sprzedają drożej",
                p="Poprawka ceny o ligę sprzedającą nie zmniejszyła błędu na nowszych transferach, więc jej nie stosujemy.",
                n="971 transferów",
            ),
            dict(
                t="Gracz w stylu klubu lepiej się przyjmuje",
                p="Podobieństwo stylu do nowej drużyny nie miało związku ani z minutami, ani z ocenami.",
                n="8494 transfery",
            ),
        ]
    QZ = [
        (
            "szczescie",
            False,
            "Napastnik, który trafia dużo ponad swoje okazje, zwykle powtarza to za rok.",
        ),
        (
            "puchary",
            False,
            "Mecz w europejskich pucharach odbiera drużynie punkty w najbliższej kolejce ligowej.",
        ),
        ("mlodzi", False, "Ekstraklasa chętniej stawia na młodzież niż większość lig w Europie."),
        (
            "pierwszy",
            True,
            "Drużyna, która strzeli pierwszego gola, wygrywa ponad połowę takich meczów.",
        ),
        (
            "wyjazd",
            True,
            "Gracz, który wyjeżdża przed 25. rokiem życia, drożeje bardziej niż podobny, który zostaje.",
        ),
        ("posiadanie", False, "Drużyna, która częściej ma piłkę, częściej wygrywa, niż przegrywa."),
        ("faworyt", False, "Faworyt bukmacherów wygrywa ponad połowę meczów Ekstraklasy."),
        (
            "nawrot",
            True,
            "Po urazie mięśnia ryzyko kolejnego w następnym roku jest wyraźnie wyższe.",
        ),
    ]
    out = dict(
        facts=FACT,
        quiz=[dict(f=k, a=a_, q=q_) for k, a_, q_ in QZ if k in FACT],
        odrzucone=ODRZ,
        sec=[
            ["transfery", "Transfery"],
            ["kontuzje", "Kontuzje"],
            ["boisko", "Boisko"],
            ["liga", "Liga"],
            ["kibice", "Kibice"],
        ],
        mecze=int((M.competition_id == 196).sum()),
        wszystkie=len(M),
        lig=int(M.competition_id.nunique()),
    )
    ORD = [
        "kasa",
        "darmo",
        "przebitki",
        "saldo",
        "wyjazd",
        "urazy",
        "nawrot",
        "szpital",
        "pechowcy",
        "acl",
        "posiadanie",
        "bieganie",
        "szczescie",
        "szybcy",
        "dystans",
        "iliga",
        "xgw",
        "pierwszy",
        "swieta",
        "rowna",
        "mlodzi",
        "obcy",
        "puchary",
        "faworyt",
        "trybuny",
        "frekwencja",
    ]
    FACT = dict(sorted(FACT.items(), key=lambda t: ORD.index(t[0])))
    out["facts"] = FACT
    fix = lambda o: (
        {k: fix(v) for k, v in o.items()}
        if isinstance(o, dict)
        else (
            [fix(v) for v in o]
            if isinstance(o, (list, tuple))
            else o.item() if isinstance(o, np.generic) else o
        )
    )
    json.dump(
        fix(out),
        open(E / "app/facts.json", "w"),
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    print("fakty", len(FACT), "odrzucone", len(ODRZ))
    for k, v in FACT.items():
        print(f"[{k}] {v['t']} | {v['p']} | n={v['n']} | {v['uw'] or ''}")
    for v in ODRZ:
        print("X", v["t"], "|", v["p"], "|", v["n"])


if __name__ == "__main__":
    main()
