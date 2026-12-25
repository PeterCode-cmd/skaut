"""Krok 6d: czy gracz jest w zasiegu Ekstraklasy. Sama cena nie wystarcza: swietny gracz wart 1,2 mln euro trafi gdzie indziej.
Model: jesli gracz zmienia lige, to czy trafia na poziom Ekstraklasy lub nizej. Potem skala: ilu graczy, ktorzy naprawde tu przyszli, bylo trudniej dostepnych.
Wynik: data/engine/app/reach.json {id: 0-100} i reach_report.json. Pensji nie znamy, zastepuje je czesciowo zamoznosc obecnego klubu.
"""

from .base import *
from .m_market import add_level
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier as HC
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score as auc

F = ["lmv", "L", "ts", "age", "lvl", "share", "share120", "tl", "rel", "tr", "z365", "injshare"]


def prep(S, tm):
    S = S.copy()
    S["tl"] = [tm.get(k, np.nan) for k in zip(S.lig, S.team_id)]
    S["lmv"] = np.log(S.mv)
    S["rel"] = S.lmv - S.tl
    S["tr"] = np.log(S.mv / S.mv6)
    return S


def X(d, f=F):
    q = d[f].astype(float).copy()
    if "age" in f:
        q["a2"] = (d.age - 26) ** 2 / 10
        q["y"] = (23 - d.age).clip(lower=0)
    if len(f) > 1:
        for g in G[1:]:
            q[g] = (d.pg == g) * 1.0
    return q


fit = lambda q, y: (
    make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(C=0.1, max_iter=2000)).fit(
        q, y
    ),
    HC(
        max_iter=120,
        learning_rate=0.05,
        max_leaf_nodes=8,
        min_samples_leaf=50,
        l2_regularization=8,
        random_state=1,
    ).fit(q, y),
)
prob = lambda m, q: (m[0].predict_proba(q)[:, 1] + m[1].predict_proba(q)[:, 1]) / 2


def main():
    S = pd.read_parquet(E / "snap2.parquet").reset_index(drop=True)
    tm = pd.read_parquet(E / "team_mv.parquet").set_index(["c", "t"]).lv.to_dict()
    S = prep(S, tm)
    D = S[S.s_lig.notna() & (S.s_lig != S.lig) & (S.mins >= 450) & S.mv.notna()].copy()
    D["y"] = (D.s_L <= 0.05).astype(int)
    T = []
    for c, _ in C_.CUT:
        t = pd.Timestamp(c)
        D["lvl"] = add_level(S, t)[0].reindex(D.index)
        tr = D[D.t <= t - pd.Timedelta(days=365)]
        te = D[D.t == t].copy()
        for n, f in (("w", ["lmv"]), ("p", F)):
            te[n] = prob(fit(X(tr, f), tr.y), X(te, f))
        T.append(te)
    T = pd.concat(T)
    a = lambda q: dict(n=len(q), cena=float(auc(q.y, q.w)), pelny=float(auc(q.y, q.p)))
    e = T[T.s_lig == PL].drop_duplicates("player_id")
    ref = np.sort(e.p.values)
    vm = float(e.mv.quantile(0.95))
    R = dict(
        wszyscy=a(T),
        strefa=a(T[T.mv.between(8e5, 2.4e6)]),
        progi=[
            dict(p=float(g.p.mean()), obs=float(g.y.mean()), n=len(g))
            for _, g in T.groupby(pd.qcut(T.p, 5))
        ],
        n_ek=len(e),
        vmax=vm,
    )
    o = T[(T.y == 0) & (T.mv <= vm)]
    z = lambda v: np.searchsorted(ref, v, "right") / len(ref) * 100
    R["wyzej_odsiane"] = float((z(o.p) < 20).mean())
    R["ek_odsiane"] = 0.2
    pl_ = e.country.astype(str).str.contains("Pol")
    R["polacy"] = dict(
        n=int(pl_.sum()),
        mediana=float(np.median(z(e.p[pl_]))),
        dol=float(np.quantile(z(e.p[pl_]), 0.2)),
        inni=float(np.median(z(e.p[~pl_]))),
    )
    D["lvl"] = add_level(S, NOW + pd.Timedelta(days=370))[0].reindex(D.index)
    m = fit(X(D), D.y)
    C = pd.read_pickle(E / "cur.pkl").drop_duplicates("player_id")
    C = prep(C, tm)
    C = C[(C.lig != PL) & (C.mins >= 450) & C.mv.notna()]
    q = z(prob(m, X(C)))
    q = np.where(C.mv > vm, np.minimum(q, 5), q)
    O = {int(i): int(round(v)) for i, v in zip(C.player_id, q)}
    json.dump(O, open(E / "app/reach.json", "w"))
    json.dump(R, open(E / "reach_report.json", "w"), indent=1)
    print(R)
    v = pd.Series(q)
    print(
        "gracze",
        len(O),
        "w zasiegu (>=20):",
        int((v >= 20).sum()),
        "z wartosci do 2,4 mln byloby",
        int((C.mv <= 2.4e6).sum()),
    )
    s = C.assign(q=q)
    print("tani, a poza zasiegiem:")
    print(
        s[(s.mv <= 1.5e6) & (s.mv >= 8e5)]
        .sort_values(["q", "mv"])
        .head(12)[["sname", "lig", "mv", "age", "q"]]
        .to_string()
    )


if __name__ == "__main__":
    main()
