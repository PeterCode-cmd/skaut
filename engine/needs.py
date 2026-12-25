"""Krok 6b: gdzie klub potrzebuje wzmocnien. Model uczony na tym, na ktorych pozycjach kluby z 27 lig po roku mialy w skladzie nowych graczy."""

from .base import *
import pickle
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score as auc

SL = {"GK": 1, "CB": 2, "FB": 2, "CM": 3, "AM": 2, "ST": 1}
F = ["zr", "vr", "rel", "deep", "old", "agem", "sh"]
X = lambda q: pd.concat(
    [q[F], pd.get_dummies(q.g).reindex(columns=G).fillna(0).astype(float)], axis=1
)


def rows(s):
    """jeden wiersz na druzyne i pozycje; s: gracze z kolumnami team_id,pg,lig,z365,mv,share120,mins,age"""
    s = s[s.mins >= 90].copy()
    s["lv"] = np.log(s.mv)
    R = []
    for (t, g), d in s.groupby(["team_id", "pg"]):
        d = d.sort_values("share120", ascending=False)
        c = d.head(SL[g])
        R.append(
            dict(
                team=t,
                g=g,
                lig=d.lig.iloc[0],
                z=c.z365.mean(),
                lv=c.lv.mean(),
                deep=int((d.mins >= 700).sum()) - SL[g],
                age=c.age.max(),
                agem=c.age.mean(),
                sh=c.share120.clip(0, 1).mean(),
            )
        )
    d = pd.DataFrame(R).dropna(subset=["z", "age"])
    k = d.groupby(["lig", "g"])
    d["zr"] = k.z.rank(pct=True)
    d["vr"] = k.lv.rank(pct=True).fillna(0.5)
    d["rel"] = (d.lv - d.groupby("team").lv.transform("mean")).fillna(0)
    d["old"] = (d.age - 30).clip(lower=0)
    d["sh"] = d.sh.fillna(0.5)
    return d


def main():
    S = pd.read_parquet(E / "snap.parquet")
    x = pd.read_parquet(E / "pm.parquet", columns=["player_id", "team_id", "date", "minutes", "pg"])
    R = []
    for t in sorted(S.t.unique())[:-1]:
        hz = min(t + pd.Timedelta(days=365), NOW)
        b = x[(x.date >= t) & (x.date < hz)]
        a = x[(x.date < t) & (x.date >= t - pd.Timedelta(days=400))]
        old = set(zip(a.player_id, a.team_id))
        b = b.assign(new=[k not in old for k in zip(b.player_id, b.team_id)])
        b["mn"] = b.minutes * b.new
        y = b.groupby(["team_id", "pg"])[["mn", "minutes"]].sum()
        d = rows(S[S.t == t])
        k = pd.MultiIndex.from_frame(d[["team", "g"]])
        d["y"] = (y.mn / y.minutes).reindex(k).values
        R.append(d[d.y.notna()].assign(t=t))
    d = pd.concat(R)
    d["yy"] = (d.y >= 0.4) * 1
    fit = lambda q: make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=1000)).fit(
        X(q), q.yy
    )
    rep = []
    for te in [str(C_.PELNE - pd.DateOffset(months=6))[:10], str(C_.PELNE.date())]:
        a, q = d[d.t + pd.Timedelta(days=365) <= te], d[d.t == te]
        p = fit(a).predict_proba(X(q))[:, 1]
        hand = 0.5 * (1 - q.zr) + 0.14 * (q.deep < 1) + 0.12 * (q.age >= 31)
        k = (q.lig == PL).values
        rep.append(
            dict(
                okno=te,
                n=len(q),
                auc=float(auc(q.yy, p)),
                reczne=float(auc(q.yy, hand)),
                auc_pl=float(auc(q.yy[k], p[k])),
                n_pl=int(k.sum()),
                kwintyle=[float(v) for v in q.yy.groupby(pd.qcut(p, 5)).mean()],
            )
        )
    full = d[d.t <= C_.PELNE]
    m = fit(full)
    base = full.groupby("g").yy.mean().to_dict()
    json.dump(dict(testy=rep, n=len(full), baza=base), open(E / "needs_report.json", "w"))
    pickle.dump(dict(m=m, base=base), open(E / "needs.pkl", "wb"))
    print(rep, base)


if __name__ == "__main__":
    main()
