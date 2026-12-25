"""Krok 3: sila lig w bramkach. Ile bramek daje przewaga wartosci skladu (mecze ligowe), a potem kontrola na pucharach europejskich."""

from .base import *
import duckdb

TM = {
    "PL1": 196,
    "TS1": 122,
    "A1": 38,
    "C1": 69,
    "SE1": 67,
    "NO1": 59,
    "KR1": 252,
    "RO1": 189,
    "SER1": 182,
    "BE1": 40,
    "NL1": 57,
    "PO1": 61,
    "DK1": 46,
    "TR1": 71,
    "GR1": 135,
    "SC1": 64,
    "IT1": 55,
    "L1": 54,
    "FR1": 53,
    "GB1": 47,
    "ES1": 87,
}


def cups(M, po):
    """mecze pucharowe, ktorych nie ma jeszcze w zbiorze Transfermarkt: kluby z ich liga i sila z meczow ligowych tego samego sezonu"""
    from .rating import strength as dom

    C = pd.read_parquet(E / "cups_matches.parquet")
    C = C[C.date.astype(str) > po]
    d = pd.to_datetime(C.date)
    C["y"] = d.dt.year - (d.dt.month < 7)
    inv = {v: a for a, v in TM.items()}
    O = []
    code = lambda l: None if l is None else inv.get(l, f"X{l}")
    for y, c in C.groupby("y"):
        S = dom(M[((M.date >= f"{y}-07-01") & (M.date < f"{y+1}-07-01")) | (M.season == str(y))])
        k = {t: (l, v) for (l, s, t), v in S.items()}
        f = lambda t, j: k[t][j] if t in k else None
        O.append(
            pd.DataFrame(
                dict(
                    lh=[code(f(t, 0)) for t in c.home_id],
                    la=[code(f(t, 0)) for t in c.away_id],
                    sh=[f(t, 1) for t in c.home_id],
                    sa=[f(t, 1) for t in c.away_id],
                    gh=c.home_score.values,
                    ga=c.away_score.values,
                    season=y,
                )
            )
        )
    return pd.concat(O) if O else pd.DataFrame()


def main():
    M = pd.read_parquet(E / "matches.parquet")
    M["date"] = pd.to_datetime(M.date)
    s = pd.read_parquet(E / "squad_match.parquet")
    s = s[s.role != "unavailable"]
    s["v"] = s.mv.where(s.role == "starters")
    q = s.groupby(["match_id", "team_id"]).agg(v=("v", "mean"), n=("v", "count")).reset_index()
    q = q[q.n >= 8]
    q["lv"] = np.log(q.v)
    m = (
        M[M.date >= C_.S1]
        .merge(
            q[["match_id", "team_id", "lv"]],
            left_on=["match_id", "home_id"],
            right_on=["match_id", "team_id"],
        )
        .merge(
            q[["match_id", "team_id", "lv"]],
            left_on=["match_id", "away_id"],
            right_on=["match_id", "team_id"],
            suffixes=("h", "a"),
        )
    )
    tm = (
        pd.concat(
            [
                m[["competition_id", "home_id", "lvh"]].set_axis(["c", "t", "lv"], axis=1),
                m[["competition_id", "away_id", "lva"]].set_axis(["c", "t", "lv"], axis=1),
            ]
        )
        .groupby(["c", "t"])
        .lv.mean()
        .reset_index()
    )
    a = tm.set_index(["c", "t"]).lv
    m["d"] = [a[c, h] - a[c, w] for c, h, w in zip(m.competition_id, m.home_id, m.away_id)]
    y = (m.home_score - m.away_score).clip(-4, 4)
    X = np.column_stack([np.ones(len(m)), m.d])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    se = (y - X @ b).std() / np.sqrt(len(m)) / m.d.std()
    top = tm.groupby("c").lv.mean()
    L = (top - top[PL]) * b[1]
    print(
        "mecze",
        len(m),
        "przewaga domu",
        b[0].round(2),
        "bramki na ln(wartosc)",
        b[1].round(3),
        "+/-",
        round(1.96 * se, 3),
    )
    # kontrola: puchary europejskie 2022-26 (Transfermarkt), sila klubu w lidze z meczow ligowych
    c = duckdb.connect(str(D / "tm.duckdb"), read_only=True)
    g = c.execute(
        "select competition_id c,competition_type t,season,date d,home_club_id h,away_club_id a,home_club_goals gh,away_club_goals ga from games where season>=2022 and home_club_goals is not null"
    ).df()
    dom = g[(g.t == "domestic_league") & g.c.isin(TM)]
    lig = {}
    st = {}
    for (cc, ss), z in dom.groupby(["c", "season"]):
        i = pd.Index(sorted(set(z.h) | set(z.a)))
        A = np.zeros((len(z), len(i) + 1))
        r = np.arange(len(z))
        A[r, i.get_indexer(z.h)] = 1
        A[r, i.get_indexer(z.a)] = -1
        A[:, -1] = 1
        bb = np.linalg.solve(
            A.T @ A + np.diag(np.r_[np.full(len(i), 5.0), 0.01]),
            A.T @ (z.gh - z.ga).clip(-4, 4).values,
        )
        for k, v in zip(i, bb):
            lig[ss, k] = cc
            st[ss, k] = v
    e = g[
        g.c.isin(["CL", "EL", "ECLQ", "CLQ", "ELQ", "UCOL", "ECL", "KLUB", "CLI"])
        | g.t.str.contains("international", na=False)
    ].copy()
    f = lambda d, s_, k: (
        d.get((s_, k))
        if (s_, k) in d
        else (d.get((s_ - 1, k)) if (s_ - 1, k) in d else d.get((s_ + 1, k)))
    )
    for w in ("h", "a"):
        e["l" + w] = [f(lig, x, k) for x, k in zip(e.season, e[w])]
        e["s" + w] = [f(st, x, k) for x, k in zip(e.season, e[w])]
    po = str(e.d.max())[:10]
    e = pd.concat([e, cups(M, po)], ignore_index=True).dropna(subset=["lh", "la", "sh", "sa"])
    e = e[e.lh != e.la]
    i = pd.Index(sorted(set(e.lh) | set(e.la)))
    A = np.zeros((len(e), len(i) + 1))
    r = np.arange(len(e))
    A[r, i.get_indexer(e.lh)] = 1
    A[r, i.get_indexer(e.la)] = -1
    A[:, -1] = 1
    yy = (e.gh - e.ga).clip(-4, 4) - (e.sh - e.sa)
    bb = np.linalg.solve(A.T @ A + np.diag(np.r_[np.full(len(i), 2.0), 0.01]), A.T @ yy.values)
    e.assign(
        cl=[TM[k] if k in TM else int(str(k)[1:]) for k in e.lh],
        ca=[TM[k] if k in TM else int(str(k)[1:]) for k in e.la],
        season=e.season.astype(int),
    )[["season", "cl", "ca", "sh", "sa", "gh", "ga"]].to_parquet(E / "euro_games.parquet")
    U = pd.Series(bb[:-1], index=[TM[k] if k in TM else int(k[1:]) for k in i])
    U -= U[PL]
    cn = pd.Series(np.abs(A[:, :-1]).sum(0), index=U.index)
    T = pd.DataFrame(dict(liga=pd.Series(LEAGUE), z_wartosci=L, z_pucharow=U, mecze=cn)).dropna(
        subset=["z_wartosci"]
    )
    T["mv"] = np.exp(top)
    k = T.z_pucharow.notna()
    kk = k & (T.mecze >= 20)
    R = dict(
        korelacja=float(T.z_wartosci[kk].corr(T.z_pucharow[kk])),
        n=int(kk.sum()),
        mecze=int(len(e)),
        bramki_na_ln=float(b[1]),
    )
    # laczna ocena: puchary wazone liczba meczow, reszta z wartosci
    lin = np.polyfit(T.z_wartosci[k], T.z_pucharow[k], 1, w=np.sqrt(T.mecze[k]))
    T["fit"] = np.polyval(lin, T.z_wartosci)
    T.fit -= T.fit[PL]
    w = (T.mecze / (T.mecze + 60)).where(k, 0).fillna(0)
    T["L"] = w * T.z_pucharow.fillna(0) + (1 - w) * T.fit
    T.L -= T.L[PL]
    R["nachylenie"] = float(lin[0])
    # ligi bez pucharow w Polsce: I liga nie ma wartosci dla druzyn -> jeden poziom nizej niz Ekstraklasa, z wartosci
    print(T.sort_values("L", ascending=False).round(2).to_string())
    print(R)
    T.reset_index(names="id").to_parquet(E / "leagues.parquet")
    tm.to_parquet(E / "team_mv.parquet")
    json.dump(R, open(E / "strength_report.json", "w"))


if __name__ == "__main__":
    main()
