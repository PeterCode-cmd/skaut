"""Krok 5: poziom = prognoza oceny (oczyszczonej z kontekstu) na najblizsze miesiace. Sprawdzamy, ile wnosi forma, procesy i wiek."""

from .base import *
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor as H
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer


def X_(S, which="all"):
    X = pd.DataFrame(index=S.index)
    long = ["z365", "z120", "z45"]
    proc = [c for c in S if c.startswith("p_")]
    X[long] = S[long]
    X["lt"] = np.log1p(S.nz365)
    X["share"] = S.share
    X["share120"] = S.share120
    X["ts"] = S.ts
    X["age"] = S.age
    X["age2"] = (S.age - 26) ** 2
    X[proc] = S[proc]
    if which == "long":
        return X[["z365", "lt"]]
    if which == "form":
        return X[["z365", "lt", "z120", "z45", "share", "share120"]]
    return X


def fit(S, w, gb=False):
    M = {}
    for g in G:
        d = S[S.pg == g]
        X = X_(d, w)
        if gb:
            m = H(
                max_iter=150,
                learning_rate=0.05,
                max_leaf_nodes=8,
                min_samples_leaf=60,
                l2_regularization=10,
                random_state=1,
            ).fit(X, d.y_z, sample_weight=d.y_n.clip(upper=25))
        else:
            X = X.dropna(axis=1, how="all")
            m = make_pipeline(
                SimpleImputer(strategy="constant", fill_value=0, keep_empty_features=True),
                StandardScaler(),
                RidgeCV(np.logspace(1, 4, 10)),
            )
            m.fit(X, d.y_z, ridgecv__sample_weight=d.y_n.clip(upper=25).values)
        M[g] = (m, list(X.columns))
    return M


def pred(M, S, w):
    p = pd.Series(np.nan, index=S.index)
    for g in G:
        d = S[S.pg == g]
        if len(d):
            p[d.index] = M[g][0].predict(X_(d, w)[M[g][1]])
    return p


def main():
    S = pd.read_parquet(E / "snap.parquet")
    ok = S.y_z.notna() & (S.mins >= 450) & (S.y_n >= 5)
    S = S[ok].reset_index(drop=True)
    R = {}
    # test: dwie ostatnie migawki, nauka tylko na migawkach, ktorych wynik zakonczyl sie wczesniej
    for te, tr in C_.CUT[-2:]:
        A, B = S[S.t <= tr], S[S.t == te].copy()
        B["sama ocena"] = B.z365
        B["ostatnie 6 tyg."] = B.z45
        for n, w, gb in (
            ("srednia z roku, skurczona", "long", 0),
            ("+ forma i minuty", "form", 0),
            ("+ procesy i wiek", "all", 0),
            ("drzewa", "all", 1),
        ):
            B[n] = pred(fit(A, w, gb), B, w)
        B["mix"] = (B["+ procesy i wiek"] + B["drzewa"]) / 2
        C = [
            "sama ocena",
            "ostatnie 6 tyg.",
            "srednia z roku, skurczona",
            "+ forma i minuty",
            "+ procesy i wiek",
            "drzewa",
            "mix",
        ]
        v = B[B.pg != ""]
        f = lambda v: {
            c: round(
                float(
                    np.corrcoef(
                        v[c] - v.groupby("pg")[c].transform("mean"),
                        v.y_z - v.groupby("pg").y_z.transform("mean"),
                    )[0, 1]
                ),
                3,
            )
            for c in C
        }
        R[te] = dict(
            n=len(v),
            r=f(v),
            n_pl=int((v.lig == PL).sum()),
            r_pl=f(v[v.lig == PL]),
            po_pozycjach={g: round(float(v[v.pg == g].mix.corr(v[v.pg == g].y_z)), 2) for g in G},
            zmiana_ligi=(int((v.n_lig != v.lig).sum()), f(v[v.n_lig != v.lig])),
        )
    print(json.dumps(R, indent=1))
    json.dump(R, open(E / "level_report.json", "w"))
    M = fit(S, "form")
    for g in G:
        m, c = M[g]
        print(g, dict(zip(c, (m[-1].coef_).round(3))))


if __name__ == "__main__":
    main()
