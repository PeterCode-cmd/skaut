"""Krok 5b: ruchy do Premier League i LaLiga, ktorych FotMob u nas nie obejmuje.
Zrodlo: otwarty zbior Transfermarkt (pobrany raz, konczy sie latem 2026) i transfery z profili. Wynik: data/engine/top_moves.parquet
"""

from .base import *
from .detail import tm_match
from scout.common import norm

TOP = {"GB1": 47, "ES1": 87}
CORE = lambda s: frozenset(
    w
    for w in norm(s).split()
    if w
    not in (
        "football",
        "club",
        "fc",
        "cf",
        "de",
        "futbol",
        "association",
        "afc",
        "the",
        "rcd",
        "rc",
        "ud",
        "ca",
        "sad",
        "balompie",
        "real",
        "and",
        "deportivo",
        "city",
        "united",
    )
) or frozenset(norm(s).split())


def main():
    sm = (
        pd.read_parquet(E / "squad_match.parquet", columns=["player_id", "name"])
        .dropna()
        .drop_duplicates("player_id", keep="last")
    )
    born = pd.read_parquet(E / "born.parquet").born
    nm = dict(zip(sm.player_id.astype(int), sm.name))
    bd = {int(k): v for k, v in born.items()}
    T, R = tm_match(list(nm), nm, bd)
    pid = pd.read_csv(D / "raw/players.csv.gz", usecols=["player_id"]).player_id
    inv = {int(pid[j]): i for i, j in R.items()}
    print("gracze", len(nm), "rozpoznani w TM", len(R))
    a = pd.read_csv(
        D / "raw/appearances.csv.gz",
        usecols=["player_id", "player_club_id", "date", "competition_id"],
    )
    a = a[a.competition_id.isin(TOP) & (a.date >= "2023-07-01") & a.player_id.isin(inv)]
    o = [
        pd.DataFrame(
            dict(
                player_id=a.player_id.map(inv),
                date=a.date,
                lig=a.competition_id.map(TOP),
                club=-a.player_club_id,
                src="mecz",
            )
        )
    ]
    # kluby najwyzszej klasy w danym sezonie z rozegranych meczow; po ostatnim sezonie w zbiorze sklad lig z tego sezonu
    g = pd.read_csv(D / "raw/games.csv.gz", usecols=["competition_id", "season", "home_club_id"])
    g = g[g.competition_id.isin(TOP)]
    OST = int(g.season.max())
    top = {(s, c): TOP[k] for k, s, c in zip(g.competition_id, g.season, g.home_club_id)}
    t = pd.read_csv(
        D / "raw/transfers.csv.gz", usecols=["player_id", "transfer_date", "to_club_id"]
    )
    t = t[t.player_id.isin(inv) & (t.transfer_date >= "2023-06-01")]
    y = t.transfer_date.str[:4].astype(int) - (t.transfer_date.str[5:7].astype(int) < 6)
    t["lig"] = [top.get((min(a_, OST), c)) for a_, c in zip(y, t.to_club_id)]
    t = t[t.lig.notna()]
    o.append(
        pd.DataFrame(
            dict(
                player_id=t.player_id.map(inv),
                date=t.transfer_date,
                lig=t.lig,
                club=-t.to_club_id,
                src="transfer",
            )
        )
    )
    cl = pd.read_csv(D / "raw/clubs.csv.gz", usecols=["club_id", "name", "domestic_competition_id"])
    cl = cl[[(OST, c) in top for c in cl.club_id]]
    K = {}
    for c, n, l in zip(cl.club_id, cl.name, cl.domestic_competition_id):
        K[CORE(n)] = (TOP[l], c)
    M = pd.read_parquet(E / "matches.parquet", columns=["home_id", "date"])
    kn = set(M[M.date.astype(str) >= str(C_.S0.date())].home_id)
    f = pd.read_parquet(E / "transfers.parquet")
    f["date"] = f.date.str[:10]
    f = f[
        (f.date >= str((C_.S0 - pd.Timedelta(days=30)).date()))
        & (f.date <= str(NOW.date()))
        & ~f.to_id.isin(kn)
    ].copy()
    h = {}
    for n in f.to_club.dropna().unique():
        w = CORE(n)
        c = [v for k, v in K.items() if w and (w <= k or k <= w)]
        if len(c) == 1 and not re.search(r" (B|II|U\d\d)$", n):
            h[n] = c[0]
    f = f[f.to_club.isin(h)]
    o.append(
        pd.DataFrame(
            dict(
                player_id=f.player_id,
                date=f.date,
                lig=f.to_club.map(lambda n: h[n][0]),
                club=f.to_club.map(lambda n: -h[n][1]),
                src="profil",
            )
        )
    )
    print("kluby z profili", len(h), sorted(h)[:45])
    x = pd.concat(o)
    x["date"] = pd.to_datetime(x.date)
    x.to_parquet(E / "top_moves.parquet")
    print(
        x.groupby("src").agg(
            n=("player_id", "size"), gracze=("player_id", "nunique"), do=("date", "max")
        )
    )


import re


def overlay(S, sm):
    """dopisuje s_team i s_lig graczom, ktorzy w ciagu roku byli glownie w Premier League albo LaLiga"""
    x = pd.read_parquet(E / "top_moves.parquet")
    n = 0
    for t in S.t.unique():
        q = x[(x.date >= t + pd.Timedelta(days=50)) & (x.date < t + pd.Timedelta(days=365))]
        tr = x[(x.src != "mecz") & (x.date >= t) & (x.date < t + pd.Timedelta(days=365))]
        z = sm[(sm.date >= t + pd.Timedelta(days=50)) & (sm.date < t + pd.Timedelta(days=365))]
        my = z.groupby("player_id").size()
        lastz = z.groupby("player_id").date.max()
        ap = q[q.src == "mecz"].groupby("player_id").size()
        lc = (
            pd.concat([q[q.src == "mecz"], tr])
            .sort_values("date")
            .drop_duplicates("player_id", keep="last")
            .set_index("player_id")
        )
        i = S.index[
            (S.t == t) & S.player_id.isin(lc.index) & ~S.s_lig.isin([47, 87])
        ]  # od 2024/25 kluby PL i LaLiga znamy ze skladow
        for k in i:
            p = S.at[k, "player_id"]
            r = lc.loc[p]
            # wiecej meczow tam niz u nas albo transfer, po ktorym zniknal z naszych skladow
            if ap.get(p, 0) >= max(3, 0.6 * my.get(p, 0)) or (
                r.src != "mecz"
                and (p not in lastz.index or lastz[p] <= r.date + pd.Timedelta(days=30))
            ):
                S.at[k, "s_team"] = float(r.club)
                S.at[k, "s_lig"] = float(r.lig)
                n += 1
    print("ruchy do PL/LaLiga dopisane", n, S[S.s_lig.isin([47, 87])].groupby("t").size().to_dict())
    return S


if __name__ == "__main__":
    main()
