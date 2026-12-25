"""Krok 6: wartosc modelowa, wzrost za rok, scenariusze odejscia i silnik transferu. Wszystko testowane w przyszlosc."""

from .base import *
from .m_level import fit as lfit, pred as lpred
from sklearn.ensemble import (
    HistGradientBoostingRegressor as HR,
    HistGradientBoostingClassifier as HC,
)
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score as auc, brier_score_loss as br

gi = {g: i for i, g in enumerate(G)}
KW = dict(learning_rate=0.05, l2_regularization=8, random_state=1)
PRO = [
    "p_goals",
    "p_xg_non_penalty",
    "p_xa",
    "p_chances_created",
    "p_dribbles_succeeded",
    "p_passes_into_final_third",
    "p_pass_acc",
    "p_duel",
    "p_aer",
    "p_touches_in_opposition_box",
    "p_recoveries",
    "p_interceptions",
    "p_tackles",
]


def add_level(S, cut):
    """poziom z modelu uczonego tylko na migawkach zakonczonych przed 'cut'"""
    tr = S[(S.t + pd.Timedelta(days=364) <= cut) & S.y_z.notna() & (S.mins >= 450) & (S.y_n >= 5)]
    M = lfit(tr, "all")
    return lpred(M, S, "all"), M


def fair_X(S):
    X = S[["age", "share", "share120", "L", "ts", "abs", "lvl", "z365", "apps"] + PRO].copy()
    X["g"] = S.pg.map(gi)
    X["ga"] = S.r_goals.fillna(0) + 0
    return X


def fair(S):
    d = S[S.mv.notna() & (S.mins >= 450)]
    X = fair_X(d)
    y = np.log(d.mv)
    p = pd.Series(np.nan, index=S.index)
    for a, b in GroupKFold(5).split(X, y, d.player_id):
        m = HR(max_iter=220, max_leaf_nodes=20, min_samples_leaf=40, **KW).fit(X.iloc[a], y.iloc[a])
        p[X.index[b]] = m.predict(X.iloc[b])
    m = HR(max_iter=220, max_leaf_nodes=20, min_samples_leaf=40, **KW).fit(X, y)
    n = S.index.difference(d.index)
    q = S.loc[n]
    q = q[q.mins >= 450]
    if len(q):
        p[q.index] = m.predict(fair_X(q))
    return p, m


TOPL = (53, 54, 55, 47, 87)  # z tych lig prawie nie ma dokad awansowac, wiec nie liczymy szansy


def fairgap(d):
    """luka cena-model bez regresji do sredniej: samo to, ze ktos jest drogi albo mlody, nie robi z niego 'za drogiego'. Porownujemy go z graczami o podobnej cenie i wieku, w tej samej lidze"""
    g = d.fair - np.log(d.mv)
    ok = g.notna() & d.age.notna()
    l = np.log(d.mv[ok])
    X = np.column_stack(
        [
            np.ones(ok.sum()),
            l,
            l**2,
            d.age[ok],
            d.age[ok] ** 2,
            *[(d.pg[ok] == k) * 1.0 for k in G[1:]],
        ]
    )
    r = g[ok] - X @ np.linalg.lstsq(X, g[ok].values, rcond=None)[0]
    k = d.lig[ok]
    n = k.map(k.value_counts())
    r = r - r.groupby(k).transform("mean") * n / (n + 30)
    return r.reindex(d.index).clip(-1.1, 1.1)


def gr_X(S, full=True):
    X = pd.DataFrame(
        dict(
            lmv=np.log(S.mv),
            age=S.age,
            mom=np.log(S.mv / S.mv_prev),
            mom6=np.log(S.mv / S.mv6),
            L=S.L,
            g=S.pg.map(gi),
        )
    )
    if full:
        X = X.assign(
            lvl=S.lvl,
            z365=S.z365,
            z120=S.z120,
            share=S.share,
            share120=S.share120,
            ts=S.ts,
            gap=S.fair - np.log(S.mv),
            **{c: S[c] for c in PRO[:8]},
        )
    return X


def main():
    S = pd.read_parquet(E / "snap.parquet").reset_index(drop=True)
    T = pd.read_parquet(E / "transfers.parquet")
    T["date"] = pd.to_datetime(T.date)
    R = {}
    # cel transferu takze bez minut: kadra meczowa po dacie
    M = pd.read_parquet(E / "matches.parquet")[["match_id", "date", "competition_id"]]
    M["date"] = pd.to_datetime(M.date)
    sm = pd.read_parquet(
        E / "squad_match.parquet", columns=["match_id", "team_id", "team", "player_id"]
    ).merge(M, on="match_id")
    S["s_team"] = np.nan
    S["s_lig"] = np.nan
    for t in S.t.unique():
        z = (
            sm[(sm.date >= t + pd.Timedelta(days=50)) & (sm.date < t + pd.Timedelta(days=365))]
            .groupby(["player_id", "team_id", "competition_id"])
            .size()
            .reset_index(name="n")
            .sort_values("n")
            .drop_duplicates("player_id", keep="last")
            .set_index("player_id")
        )
        i = S.t == t
        S.loc[i, "s_team"] = S.player_id[i].map(z.team_id)
        S.loc[i, "s_lig"] = S.player_id[i].map(z.competition_id)
    from .topleagues import overlay

    S = overlay(S, sm)
    LG = pd.read_parquet(E / "leagues.parquet").set_index("id").L
    S["s_L"] = S.s_lig.map(LG)
    TT = pd.read_parquet(E / "teams.parquet")
    TT["y"] = TT.season.str[:4].astype(int)
    ts = {
        (c, k, y): v
        for c, k, v, y in TT[["competition_id", "team_id", "strength", "y"]].itertuples(index=False)
    }
    yy = S.t.dt.year.where(S.t.dt.month >= 7, S.t.dt.year - 1)
    S["s_ts"] = [
        ts.get((c, k, y), ts.get((c, k, y - 1), np.nan)) for c, k, y in zip(S.s_lig, S.s_team, yy)
    ]
    # sila celu znana PRZED transferem: sezon poprzedni, a dla wartosci klubu srednia wycena
    S["d_ts"] = [ts.get((c, k, y - 1), np.nan) for c, k, y in zip(S.s_lig, S.s_team, yy)]
    S["s_abs"] = S.s_L + S.d_ts.fillna(-0.3)
    C26 = C_.PELNE
    C25 = C26 - pd.DateOffset(years=1)

    def prep(cut):
        Z = S.copy()
        Z["lvl"], _ = add_level(Z, cut)
        Z["fair"] = np.nan
        for t in Z.t.unique():
            i = Z.t == t
            if Z[i].mv.notna().sum() > 500:
                Z.loc[i, "fair"] = fair(Z[i])[0]
        return Z

    Z = prep(C26)
    # --- 1. wartosc modelowa: czy luka zapowiada zmiane ceny?
    d = Z[(Z.t == C26) & Z.y_mv.notna() & Z.fair.notna() & Z.mv.notna()].copy()
    d["gap"] = fairgap(d)
    d["ch"] = np.log(d.y_mv / d.mv)
    nk = Z[(Z.t == C26) & Z.fair.notna() & Z.mv.notna()]
    pl = d.lig == PL
    dom = float(np.polyfit(d.gap, d.ch, 1)[0])
    R["fair"] = dict(
        n=len(d),
        domkniecie=dom,
        r2=float(
            1
            - ((np.log(nk.mv) - nk.fair) ** 2).sum()
            / ((np.log(nk.mv) - np.log(nk.mv).mean()) ** 2).sum()
        ),
        corr_gap_zmiana=float(d.gap.corr(d.ch)),
        corr_pl=float(d.gap[pl].corr(d.ch[pl])),
        kwintyle=[
            dict(
                luka=float(np.exp(g.gap.mean()) - 1),
                zmiana=float(np.exp(g.ch.median()) - 1),
                n=len(g),
            )
            for _, g in d.groupby(pd.qcut(d.gap, 5))
        ],
    )
    # --- 2. wzrost wartosci za rok
    ok = Z.mv.notna() & Z.y_mv.notna() & (Z.mv > 30000)
    tr = Z[ok & (Z.t <= C25) & (Z.mins >= 300)]
    te = Z[ok & (Z.t == C26) & (Z.mins >= 300)]
    y = lambda q: np.log(q.y_mv / q.mv).clip(-2.5, 2.5)
    g = {}
    for n, f in (("wiek i trend", 0), ("+ gra", 1)):
        m = HR(
            loss="absolute_error", max_iter=200, max_leaf_nodes=12, min_samples_leaf=60, **KW
        ).fit(gr_X(tr, f), y(tr))
        p = pd.Series(m.predict(gr_X(te, f)), index=te.index)
        g[n] = {
            k: dict(
                mae=float((y(te)[q] - p[q]).abs().mean()),
                r=float(y(te)[q].corr(p[q])),
                n=int(q.sum()),
            )
            for k, q in (("all", te.lig > 0), ("pl", te.lig == PL))
        }
    g["bez zmian"] = {
        k: dict(mae=float(y(te)[q].abs().mean()))
        for k, q in (("all", te.lig > 0), ("pl", te.lig == PL))
    }
    Q = [0.1, 0.25, 0.5, 0.75, 0.9]
    qp = np.sort(
        np.column_stack(
            [
                HR(
                    loss="quantile",
                    quantile=k,
                    max_iter=140,
                    max_leaf_nodes=10,
                    min_samples_leaf=80,
                    **KW,
                )
                .fit(gr_X(tr), y(tr))
                .predict(gr_X(te))
                for k in Q
            ]
        ),
        axis=1,
    )
    yt = y(te).values
    q = (te.lig == PL).values
    g["cover80"] = [
        float(((yt >= qp[:, 0]) & (yt <= qp[:, 4])).mean()),
        float(((yt >= qp[:, 0]) & (yt <= qp[:, 4]))[q].mean()),
    ]
    g["n_train"] = len(tr)
    R["growth"] = g
    # --- 3. ruch w gore: silniejsza liga w ciagu roku
    Z["up"] = ((Z.s_L - Z.L >= 0.15) & (Z.s_team != Z.team_id)).astype(int)
    src = (Z.mins >= 450) & ~Z.lig.isin(TOPL)
    tr = Z[src & (Z.t <= C25)]
    te = Z[src & (Z.t.isin([C26]))]

    def uX(S, k):
        X = pd.DataFrame(
            dict(age=S.age, age2=(S.age - 23).clip(lower=0) ** 2, L=S.L, ts=S.ts, share=S.share)
        )
        X[["g" + a for a in G[1:]]] = np.column_stack([(S.pg == a) * 1.0 for a in G[1:]])
        if k > 0:
            X = X.assign(
                lvl=S.lvl,
                z365=S.z365,
                z120=S.z120,
                share120=S.share120,
                **{c: S[c] for c in PRO[:6]},
            )
        if k > 1:
            X = X.assign(lmv=np.log(S.mv), na=S.mv.isna() * 1.0)
        return X

    lr = lambda: make_pipeline(
        SimpleImputer(), StandardScaler(), LogisticRegression(C=0.1, max_iter=2000)
    )
    u = {}
    for n, k in (("wiek, liga, druzyna", 0), ("+ gra", 1), ("+ wartosc", 2)):
        a, b = uX(tr, k), uX(te, k)
        p = (
            lr().fit(a, tr.up).predict_proba(b)[:, 1]
            + HC(max_iter=120, max_leaf_nodes=8, min_samples_leaf=80, **KW)
            .fit(a, tr.up)
            .predict_proba(b)[:, 1]
        ) / 2
        pp = pd.Series(p, index=te.index)
        q = te.lig == PL
        u[n] = dict(
            auc=float(auc(te.up, p)),
            auc_pl=float(auc(te.up[q], pp[q])),
            brier=float(br(te.up, p)),
            brier_pl=float(br(te.up[q], pp[q])),
        )
    u.update(
        n=len(te),
        n_pl=int(q.sum()),
        base=float(te.up.mean()),
        base_pl=float(te.up[q].mean()),
        sr_pl=float(pp[q].mean()),
        kwintyle=[
            dict(p=float(z.p.mean()), obs=float(z.y.mean()), n=len(z))
            for _, z in pd.DataFrame(dict(p=pp, y=te.up)).groupby(pd.qcut(pp, 5))
        ],
    )
    u["ligi"] = {
        LEAGUE[int(l)]: dict(p=float(z.p.mean()), obs=float(z.y.mean()), n=len(z))
        for l, z in pd.DataFrame(dict(p=pp, y=te.up, l=te.lig)).groupby("l")
    }
    R["up"] = u
    print(json.dumps(R, indent=1, ensure_ascii=False))
    json.dump(R, open(E / "market_report.json", "w"))
    S.to_parquet(E / "snap2.parquet")
    t = T[T.date >= C_.TRZY]
    print(t.fee_text.value_counts().to_dict())


if __name__ == "__main__":
    main()
