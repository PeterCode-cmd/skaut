"""Krok 2: ocena oczyszczona z kontekstu.
a) sila druzyn w sezonie z bramek (ridge), b) ile ocena TEGO SAMEGO gracza zmienia sie z trudnoscia meczu (efekty stale),
c) sila lig z zawodnikow, ktorzy zmieniali lige (model mieszany)."""

from .base import *
import scipy.sparse as sp, scipy.sparse.linalg as sl


def ridge(X, y, w, lam):
    W = sp.diags(w)
    A = X.T @ W @ X + sp.diags(lam)
    return (
        sl.spsolve(A.tocsc(), X.T @ (w * y))
        if A.shape[0] < 4000
        else sl.cg(A, X.T @ (w * y), rtol=1e-6, maxiter=3000)[0]
    )


def strength(M):
    out = {}
    for (c, s), m in M.groupby(["competition_id", "season"]):
        t = pd.Index(sorted(set(m.home_id) | set(m.away_id)))
        n = len(m)
        i = np.arange(n)
        X = sp.csr_matrix(
            (
                np.r_[np.ones(n), -np.ones(n), np.ones(n)],
                (
                    np.r_[i, i, i],
                    np.r_[t.get_indexer(m.home_id), t.get_indexer(m.away_id), np.full(n, len(t))],
                ),
            ),
            shape=(n, len(t) + 1),
        )
        b = ridge(
            X,
            (m.home_score - m.away_score).clip(-4, 4).values.astype(float),
            np.ones(n),
            np.r_[np.full(len(t), 5.0), 0.01],
        )
        for k, v in zip(t, b):
            out[c, s, k] = v
    return out


def main():
    M = pd.read_parquet(E / "matches.parquet")
    M["date"] = pd.to_datetime(M.date)
    S = strength(M)
    x = pd.read_parquet(E / "player_match.parquet")
    xt = E / "extra_pm.parquet"
    x = pd.concat([x, pd.read_parquet(xt)], ignore_index=True) if xt.is_file() else x
    x = (
        x[x.minutes > 0]
        .drop(columns=["competition_id", "season"])
        .merge(
            M[
                [
                    "match_id",
                    "date",
                    "competition_id",
                    "season",
                    "home_id",
                    "away_id",
                    "home_score",
                    "away_score",
                ]
            ],
            on="match_id",
        )
    )
    x["opp"] = np.where(x.is_home, x.away_id, x.home_id)
    k = lambda t: [S.get(z, 0.0) for z in zip(x.competition_id, x.season, t)]
    x["s_own"] = k(x.team_id)
    x["s_opp"] = k(x.opp)
    x["edge"] = x.s_own - x.s_opp + np.where(x.is_home, 0.17, -0.17)
    x["g"] = x.position_id.map(slot)
    bk = x[x.position_id.isin([32, 38])][["match_id", "team_id"]].drop_duplicates().assign(b4=True)
    x = x.merge(bk, on=["match_id", "team_id"], how="left")
    x.loc[x.position_id.isin([62, 68, 71, 72, 78, 79]) & x.b4.notna(), "g"] = "AM"
    x = x.drop(columns="b4")  # skrajny pomocnik przed czworka obroncow to nie wahadlowy
    main = (
        x.dropna(subset=["g"])
        .groupby(["player_id", "g"])
        .minutes.sum()
        .reset_index()
        .sort_values("minutes")
        .drop_duplicates("player_id", keep="last")
        .set_index("player_id")
        .g
    )
    up = (
        pd.read_parquet(E / "squad_match.parquet", columns=["player_id", "usual_pos"])
        .dropna()
        .drop_duplicates("player_id", keep="last")
        .set_index("player_id")
        .usual_pos.map({0: "GK", 1: "CB", 2: "CM", 3: "ST"})
    )
    x["pg"] = x.player_id.map(main).fillna(x.player_id.map(up))
    x = x[x.pg.notna()]
    r = x[x.rating.notna() & (x.minutes >= 15)].copy()
    r["w"] = (r.minutes / 90).clip(upper=1)
    r["sub"] = (~r.is_starter.astype(bool)) * 1.0
    # b) nachylenie wzgledem trudnosci meczu WEWNATRZ gracza-sezonu, osobno na pozycje
    B = {}
    for g, d in r.groupby("pg"):
        gr = d.groupby(["player_id", "season", "competition_id"])
        wm = lambda c: (d[c] * d.w).groupby([d.player_id, d.season, d.competition_id]).transform(
            "sum"
        ) / d.w.groupby([d.player_id, d.season, d.competition_id]).transform("sum")
        Z = np.column_stack([d[c] - wm(c) for c in ("edge", "sub")])
        y = (d.rating - wm("rating")).values
        w = d.w.values
        B[g] = np.linalg.solve((Z * w[:, None]).T @ Z, (Z * w[:, None]).T @ y)
    # wlasna druzyna: ile rosnie ocena gracza, ktory w TEJ SAMEJ lidze przechodzi do silniejszej druzyny (nie tyle samo co latwiejszy rywal)
    r["a0"] = r.rating - [
        B[g][0] * e + B[g][1] * s for g, e, s in zip(r.pg, r.edge - r.s_own, r["sub"])
    ]
    c = (
        r.groupby(["player_id", "competition_id", "season", "team_id"])
        .agg(a=("a0", "mean"), n=("w", "sum"), ts=("s_own", "first"), pg=("pg", "first"))
        .reset_index()
    )
    c = c[c.n >= 6]
    c["y"] = c.season.str[:4].astype(int)
    q = c.merge(c, on=["player_id", "competition_id"], suffixes=("0", "1"))
    q = q[(q.team_id0 != q.team_id1) & (q.y1 - q.y0 == 1)]
    wq = 1 / (1 / q.n0 + 1 / q.n1)
    sl = lambda d: np.polyfit(d.ts1 - d.ts0, d.a1 - d.a0, 1, w=np.sqrt(wq[d.index]))[0]
    allb = sl(q)
    OWN = {
        g: float((len(q[q.pg0 == g]) * sl(q[q.pg0 == g]) + 300 * allb) / (len(q[q.pg0 == g]) + 300))
        for g in B
    }
    print(
        "wspolczynnik wlasnej druzyny",
        {k: round(v, 2) for k, v in OWN.items()},
        "rywala",
        {k: round(v[0], 2) for k, v in B.items()},
    )
    r["adj"] = r.a0 - r.pg.map(OWN) * r.s_own
    mu = r.groupby("pg").apply(lambda d: np.average(d.adj, weights=d.w))
    r["z"] = r.adj - r.pg.map(mu)
    # c) sila lig: z = gracz (losowy) + liga + szum
    a = (
        r.groupby(["player_id", "competition_id", "season"])
        .apply(
            lambda d: pd.Series(dict(z=np.average(d.z, weights=d.w), w=d.w.sum(), g=d.pg.iloc[0]))
        )
        .reset_index()
    )
    a = a[a.w >= 4]

    def leagues(a):
        pi = pd.Index(a.player_id.unique())
        li = pd.Index(sorted(a.competition_id.unique()))
        n = len(a)
        i = np.arange(n)
        X = sp.csr_matrix(
            (
                np.ones(2 * n),
                (
                    np.r_[i, i],
                    np.r_[pi.get_indexer(a.player_id), len(pi) + li.get_indexer(a.competition_id)],
                ),
            ),
            shape=(n, len(pi) + len(li)),
        )
        b = ridge(X, a.z.values, a.w.values, np.r_[np.full(len(pi), 4.0), np.full(len(li), 0.5)])
        L = pd.Series(b[len(pi) :], index=li)
        return L - L[PL]

    L = leagues(a)
    nm = a.groupby("player_id").competition_id.nunique()
    mv = a[a.player_id.isin(nm[nm > 1].index)].groupby("competition_id").player_id.nunique()
    # test: gracze zmieniajacy lige od 2025 r.; sila lig z danych SPRZED transferu nie jest mozliwa dla wszystkich, wiec losowa 5-krotna walidacja po graczach
    a["y"] = a.season.str[:4].astype(int)
    p = a.merge(a, on="player_id", suffixes=("0", "1"))
    p = p[
        (p.competition_id0 != p.competition_id1)
        & (p.y1 - p.y0).between(0, 1)
        & ((p.y1 > p.y0) | (p.season1.str.len() != p.season0.str.len()))
        & (p.w0 >= 8)
        & (p.w1 >= 8)
    ]
    p = p[p.y1 > p.y0]
    f = pd.util.hash_array(p.player_id.values.astype("int64")) % 5
    e = []
    for q in range(5):
        L_ = leagues(a[pd.util.hash_array(a.player_id.values.astype("int64")) % 5 != q])
        d = p[f == q]
        sh = d.w0 / (d.w0 + 8)
        e.append(
            pd.DataFrame(
                dict(
                    y=d.z1,
                    zero=0 * d.z1,
                    raw=d.z0 * sh,
                    adj=(d.z0 * sh)
                    - d.competition_id0.map(L_).values
                    + d.competition_id1.map(L_).values,
                    w=d.w1,
                )
            )
        )
    e = pd.concat(e)
    R = {
        "n_przejsc": len(e),
        **{
            k: dict(
                mae=float(np.average((e.y - e[k]).abs(), weights=e.w)), corr=float(e.y.corr(e[k]))
            )
            for k in ("zero", "raw", "adj")
        },
    }
    r["zpl"] = r.z - r.competition_id.map(
        L
    )  # skala Ekstraklasy: ta sama gra w trudniejszej lidze = wyzszy poziom (L<0 dla mocniejszych)
    sm = pd.read_parquet(E / "squad_match.parquet")
    sm = sm.merge(M[["match_id", "date", "competition_id"]], on="match_id")
    lv = (
        sm[(sm.date >= C_.ILE(176)) & sm.mv.notna()]
        .drop_duplicates("player_id", keep="last")
        .groupby("competition_id")
        .mv.median()
    )
    T = pd.DataFrame(
        dict(
            liga=[LEAGUE[i] for i in L.index],
            L=L.round(3).values,
            zmieniali=mv.reindex(L.index).values,
            mv=lv.reindex(L.index).values,
        ),
        index=L.index,
    ).sort_values("L")
    print(T.to_string())
    ok = T.mv.notna()
    R["zgodnosc_z_wartoscia"] = float(T.L[ok].corr(np.log(T.mv[ok]), "spearman"))
    R["wlasna_druzyna"] = OWN
    R["trudnosc"] = {g: [float(v) for v in b] for g, b in B.items()}
    print(json.dumps(R, indent=1, ensure_ascii=False))
    r[
        [
            "match_id",
            "player_id",
            "team_id",
            "opp",
            "date",
            "competition_id",
            "season",
            "minutes",
            "w",
            "rating",
            "adj",
            "z",
            "zpl",
            "pg",
            "edge",
            "sub",
            "is_home",
        ]
    ].to_parquet(E / "rated.parquet")
    x.to_parquet(E / "pm.parquet")
    json.dump(R, open(E / "rating_report.json", "w"))
    pd.DataFrame(
        [(c, s, t, v) for (c, s, t), v in S.items()],
        columns=["competition_id", "season", "team_id", "strength"],
    ).to_parquet(E / "teams.parquet")


if __name__ == "__main__":
    main()
