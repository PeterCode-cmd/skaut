"""Krok 6c: ile minut dostanie gracz w KONKRETNYM nowym klubie. Trzy progi: 30%, 50% i 70% minut klubu od pierwszego dnia w jego kadrze.
Etykieta liczona tylko w nowym klubie; mecze opuszczone przez zgloszony uraz lub zawieszenie nie obciazaja gracza.
Uwaga na selekcje: widzimy tylko graczy naprawde kupionych, dlatego model nie dostaje samej sily ligi, tylko gracza NA TLE klubu (cena i poziom), z kierunkiem wymuszonym.
"""

from .base import *
import pickle
from .m_market import add_level
from .build import tX
from scipy.stats import norm
from sklearn.metrics import roc_auc_score as auc, brier_score_loss as br
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import HistGradientBoostingClassifier as HC
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer

TH = (0.3, 0.5, 0.7)


def features(S, sm):
    """cechy znane w dniu t. sq = udzial meczow druzyny, w ktorych byl w kadrze; in = minuty tylko z tych meczow.
    Dlugi uraz obniza sq, a nie in, wiec nie wyglada jak lawka"""
    S = S.copy()
    S["sq365"] = np.nan
    S["sq120"] = np.nan
    for t in S.t.unique():
        i = S.t == t
        for c, k, h in (("sq365", "tm365", 365), ("sq120", "tm120", 120)):
            a = sm[
                (sm.date < t) & (sm.date >= t - pd.Timedelta(days=h)) & (sm.role != "unavailable")
            ]
            n = a.groupby("player_id").size()
            S.loc[i, c] = (S.player_id[i].map(n).fillna(0) / S[k][i]).clip(upper=1)
    S["in365"] = (S.mins / (S.sq365 * S.tm365 * 90).clip(lower=90)).clip(upper=1)
    S["in120"] = (
        (S.m120 / (S.sq120 * S.tm120 * 90).clip(lower=90)).clip(upper=1).where(S.sq120 >= 0.25)
    )
    return S


def labels(S, sm, x, M):
    """minuty w nowym klubie; tylko zmiany klubu"""
    D = S[S.s_team.notna() & (S.s_team != S.team_id) & (S.mins >= 300)].copy()
    o = []
    dt = {
        k: np.sort(v.values)
        for k, v in pd.concat(
            [
                M[["home_id", "date"]].set_axis(["t", "d"], axis=1),
                M[["away_id", "date"]].set_axis(["t", "d"], axis=1),
            ]
        )
        .groupby("t")
        .d
    }
    sm = sm[sm.player_id.isin(D.player_id)]
    x = x[x.player_id.isin(D.player_id)]
    for t, d in D.groupby("t"):
        e = min(t + pd.Timedelta(days=365), NOW)
        q = sm[(sm.date >= t) & (sm.date < e)]
        k = q.groupby(["player_id", "team_id"]).date.min()
        la = q.groupby(["player_id", "team_id"]).date.max()
        u = q[(q.role == "unavailable")].groupby(["player_id", "team_id"]).size()
        m = x[(x.date >= t) & (x.date < e)].groupby(["player_id", "team_id"]).minutes.sum()
        for i, p, c in zip(d.index, d.player_id, d.s_team):
            a = k.get((p, c))
            z = dt.get(c)
            if a is None or z is None:
                continue
            n = int(((z >= np.datetime64(a)) & (z < np.datetime64(e))).sum())
            o.append((i, n, m.get((p, c), 0.0), u.get((p, c), 0)))
    o = pd.DataFrame(o, columns=["i", "n", "m", "u"]).set_index("i")
    D = D.join(o, how="inner")
    D = D[(D.n >= 8) & (D.n - D.u >= 5)]
    D["sh"] = (D.m / ((D.n - D.u) * 90)).clip(upper=1)
    return D


SLOT = {"GK": 1, "CB": 2, "FB": 2, "CM": 3, "AM": 2, "ST": 1}


def rivals(Q):
    """obecni gracze klubu na pozycji: {(t, klub, pozycja): malejace ln(wartosci)}; Q = migawki ze wszystkimi graczami"""
    q = Q[Q.mv.notna() & (Q.m120 >= 90)]
    return {k: np.sort(np.log(g.values))[::-1] for k, g in q.groupby(["t", "team_id", "pg"]).mv}


def compete(S, RV):
    """cena gracza wobec ostatniego gracza podstawowego skladu na jego pozycji i ilu rywali jest drozszych"""
    a = []
    b = []
    for t, c, g, m in zip(S.t, S.s_team, S.pg, np.log(S.mv)):
        v = RV.get((t, c, g))
        n = SLOT.get(g, 2)
        if v is None or m != m:
            a.append(np.nan)
            b.append(np.nan)
            continue
        a.append(m - v[min(n, len(v)) - 1])
        b.append((v > m).sum() / n)
    S = S.copy()
    S["relp"] = a
    S["ahead"] = b
    return S


def fX(S):
    """gracz na tle klubu docelowego: rel = cena wobec typowego gracza klubu, dabs = o ile latwiejsze otoczenie (bramki)"""
    X = pd.DataFrame(
        dict(
            rel=np.log(S.mv) - S.c_lv,
            dabs=(S.L + S.ts) - (S.s_L + S.d_ts.fillna(-0.2)),
            lvl=S.lvl,
            z365=S.z365,
            in365=S.in365,
            in120=S.in120,
            sq365=S.sq365,
            sq120=S.sq120,
            share=S.share,
            age=S.age,
            y20=(21 - S.age).clip(lower=0),
            old=(S.age - 30).clip(lower=0),
        ),
        index=S.index,
    )
    # cechy samego gracza nie zmieniaja sie miedzy klubami, wiec nie moga zafalszowac porownania klubow
    X["lmv"] = np.log(S.mv)
    X["L"] = S.L
    X["ts"] = S.ts
    X["inj"] = S.injshare
    X["relp"] = S.relp
    X["ahead"] = S.ahead
    for c in PRO:
        X[c] = S[c]
    for a in G[1:]:
        X["g" + a] = (S.pg == a) * 1.0
    return X


PRO = [
    "p_goals",
    "p_xg_non_penalty",
    "p_xa",
    "p_chances_created",
    "p_dribbles_succeeded",
    "p_pass_acc",
    "p_duel",
    "p_recoveries",
]
MONO = {
    "rel": 1,
    "relp": 1,
    "ahead": -1,
    "dabs": 1,
    "lvl": 1,
    "z365": 1,
    "in365": 1,
    "in120": 1,
    "share": 1,
}


def lr():
    return make_pipeline(
        SimpleImputer(keep_empty_features=True),
        StandardScaler(),
        LogisticRegression(C=0.05, max_iter=3000),
    )


def gb():
    return HC(
        max_iter=140,
        learning_rate=0.05,
        max_leaf_nodes=8,
        min_samples_leaf=70,
        l2_regularization=8,
        random_state=1,
        monotonic_cst=MONO,
    )


def fit(D):
    X = fX(D)
    return {h: (lr().fit(X, D.sh >= h), gb().fit(X, D.sh >= h)) for h in TH}


def prob(m, S):
    X = fX(S)
    p = np.column_stack(
        [(m[h][0].predict_proba(X)[:, 1] + m[h][1].predict_proba(X)[:, 1]) / 2 for h in TH]
    )
    return np.minimum.accumulate(p, axis=1)


CUT = C_.CUT


def skala(w):
    """ile zmienia sie ocena na kazda bramke roznicy sily lig; srednia z ruchow w dol i w gore, dzieki czemu nie zalezy od tego, kto zmienia lige"""
    bn = pd.cut(w.dL.abs(), [0.1, 0.3, 0.6, 1, 1.5, 2.5])
    g = pd.DataFrame(dict(c=w.y_z - w.lvl, b=bn, d=w.dL > 0, a=w.dL.abs())).dropna()
    k = g.groupby(["b", "d"], observed=True).c.mean().unstack()
    ef = ((k[False] - k[True]) / 2).dropna()
    am = g.groupby("b", observed=True).a.mean()[ef.index]
    return dict(
        na_gola=float((ef / am * am).sum() / am.sum()),
        n=len(g),
        przedzialy=[dict(roznica=float(am[q]), efekt=float(ef[q])) for q in ef.index],
    )


mover = lambda: make_pipeline(SimpleImputer(), StandardScaler(), Ridge(200))
AG = (
    lambda a: np.where(a < 23, 23 - (23 - a) * 4, a) / 1.6
)  # do 23 lat rok roznicy znaczy duzo wiecej niz pozniej


def cal(z, h, c):
    y = z.sh >= h
    return dict(
        n=len(z),
        p=float(z[c].mean()),
        obs=float(y.mean()),
        auc=float(auc(y, z[c])) if y.nunique() > 1 else None,
        brier=float(br(y, z[c])),
        brier0=float(br(y, np.full(len(z), y.mean()))),
    )


def main():
    S = pd.read_parquet(E / "snap2.parquet").reset_index(drop=True)
    tm = pd.read_parquet(E / "team_mv.parquet").set_index(["c", "t"]).lv
    lm = tm.groupby("c").mean()
    S["c_lv"] = [tm.get(k, np.nan) for k in zip(S.s_lig, S.s_team)]
    S["c_lv"] = S.c_lv.fillna(S.s_lig.map(lm) - 0.2)
    S["dL"] = S.s_L - S.L
    M = pd.read_parquet(E / "matches.parquet", columns=["match_id", "date", "home_id", "away_id"])
    M["date"] = pd.to_datetime(M.date)
    sm = pd.read_parquet(
        E / "squad_match.parquet", columns=["match_id", "team_id", "player_id", "role"]
    ).merge(M[["match_id", "date"]], on="match_id")
    x = pd.read_parquet(E / "pm.parquet", columns=["player_id", "team_id", "date", "minutes"])
    S = features(S, sm)
    D = labels(S, sm, x, M)
    D = compete(D[D.s_L.notna()], rivals(S))
    D["ext"] = D.s_lig != D.lig
    R = {}
    T = []
    Z = []
    sds = []
    KN = []
    BE = []
    SK_ = []
    D[
        [
            "player_id",
            "name",
            "sname",
            "country",
            "t",
            "pg",
            "age",
            "mv",
            "mins",
            "lig",
            "team_id",
            "s_lig",
            "s_team",
            "sh",
            "n",
            "u",
            "ext",
        ]
    ].to_parquet(
        E / "arrivals.parquet"
    )  # zmiany klubu i udzial minut po nich: przyklady w panelu
    LV = {c: add_level(S, pd.Timestamp(c))[0] for c, _ in CUT}
    for c, tr in CUT:
        l = LV[c]
        W = D.assign(lvl=l.reindex(D.index))
        t = pd.Timestamp(c)
        b = W[W.t == c].copy()
        p = prob(fit(W[W.t <= tr]), b)
        for j, h in enumerate(TH):
            b[f"p{j}"] = p[:, j]
        T.append(b)
        # poziom w nowej lidze: przewidziana ocena wobec graczy tej ligi, blad liczony na danych do nauki
        w = W[W.ext & W.y_z.notna() & (W.y_n >= 6)].copy()
        w["d_ts"] = w.d_ts.fillna(-0.2)
        u = w[w.t <= tr]
        v = w[w.t == c].copy()
        m = mover().fit(tX(u), u.y_z)
        nv = S[S.t <= tr].groupby("pg").zsd.median() ** 2
        sd = float(
            np.sqrt(max(((u.y_z - m.predict(tX(u))) ** 2 - u.pg.map(nv) / u.y_n).mean(), 0.0025))
        )
        sds.append(sd)
        v["z"] = m.predict(tX(v))
        v["in80"] = ((v.y_z - v.z).abs() / np.sqrt(sd**2 + v.pg.map(nv) / v.y_n)) <= 1.28
        # czy nowy gracz bedzie ocenial sie lepiej niz obecni w jego nowym klubie: potem sprawdzamy, jak czesto tak bylo
        k_ = S.assign(lvl=l)
        st = k_[
            (k_.t <= tr)
            & (k_.mins >= 450)
            & (k_.s_team == k_.team_id)
            & k_.y_z.notna()
            & (k_.y_n >= 6)
        ]
        ls = float((st.y_z - st.lvl).std())
        a = k_[
            (k_.t == t)
            & (k_.mins >= 450)
            & (k_.s_team == k_.team_id)
            & k_.lvl.notna()
            & k_.y_z.notna()
            & (k_.y_n >= 6)
        ].sort_values("m120", ascending=False)
        a = {k: g.head(3) for k, g in a.groupby(["team_id", "pg"])}
        for r in v.itertuples():
            if r.pg != "GK" and (r.s_team, r.pg) in a:
                BE += [
                    (r.s_lig, norm.cdf((r.z - i.lvl) / np.hypot(sd, ls)), r.y_z > i.y_z, ls)
                    for i in a[r.s_team, r.pg].itertuples()
                ]
        K = S.assign(lvl=l)[(S.t == c) & (S.mins >= 450)]
        pr = []
        ob = []
        for r in v.itertuples():
            q = K[(K.lig == r.s_lig) & (K.pg == r.pg)]
            o = q[q.y_z.notna() & (q.y_n >= 6)].y_z.values
            pr.append(
                norm.cdf((r.z - q.lvl.values) / np.sqrt(sd**2 + 0.12**2)).mean() * 100
                if len(q) >= 8
                else np.nan
            )
            ob.append((o < r.y_z).mean() * 100 if len(o) >= 8 else np.nan)
        ku = skala(u)[
            "na_gola"
        ]  # skala z samych dawnych danych: gdzie gracz stal przed transferem i gdzie wyladowal po nim
        for r, o_ in zip(v.itertuples(), ob):
            q = K[(K.lig == r.s_lig) & (K.pg == r.pg)]
            if o_ == o_ and r.pg != "GK" and len(q) >= 8:
                SK_.append((norm.cdf((r.lvl - ku * r.dL - q.lvl.values) / 0.15).mean() * 100, o_))
        Z.append(v.assign(pc=pr, oc=ob))
        # podobni gracze: czy ich losy zapowiadaja los badanego
        if c != CUT[-1][0]:
            q = S.assign(
                lvl=l, ch=np.log(S.y_mv / S.mv), mvd=(S.s_L - S.L >= 0.15) & (S.s_team != S.team_id)
            )
            q = q[(q.mins >= 600) & q.mv.notna() & q.L.between(-0.65, 0.5)]
            f = lambda h: np.column_stack(
                [
                    AG(h.age),
                    np.log(h.mv) / 0.5,
                    h.lvl / 0.09,
                    h.share / 0.25,
                    h.L / 0.25,
                    h.ts / 0.6,
                ]
            )
            for g in G:
                h = q[(q.t <= tr) & (q.pg == g)].reset_index(drop=True)
                A = f(h)
                k = q[(q.t == c) & (q.pg == g)]
                k = k.sample(min(300, len(k)), random_state=1)
                B = f(k)
                for i in range(len(k)):
                    d = ((A - B[i]) ** 2).sum(1)
                    d[h.player_id.values == k.player_id.iloc[i]] = 99
                    e = h.iloc[np.argsort(d)[:90]].drop_duplicates("player_id").head(40)
                    r = k.iloc[i]
                    KN.append(
                        (
                            r.age,
                            r.lig,
                            e.mvd.mean(),
                            bool(r.mvd),
                            (e.ch > np.log(1.25)).sum() / max(e.ch.notna().sum(), 1),
                            float(r.ch > np.log(1.25)) if r.ch == r.ch else np.nan,
                        )
                    )
    T = pd.concat(T)
    grp = {
        "wszyscy": T.sh >= 0,
        "zmiana ligi": T.ext,
        "w tej samej lidze": ~T.ext,
        "do 21": T.age < 21,
        "21-23": T.age.between(21, 24),
        "30+": T.age >= 30,
        "do Ekstraklasy": (T.s_lig == PL) & T.ext,
        "z Ekstraklasy": (T.lig == PL) & T.ext,
        "awans": T.dL > 0.15,
        "dlugo poza kadra": T.sq120 < 0.4,
    }
    R["minuty"] = {
        n: {str(int(h * 100)): cal(T[q], h, f"p{j}") for j, h in enumerate(TH)}
        for n, q in grp.items()
    }
    R["okna"] = {c: cal(T[T.t == c], 0.5, "p1") for c, _ in CUT}
    R["kwintyle"] = [
        dict(p=float(g.p1.mean()), obs=float((g.sh >= 0.5).mean()), n=len(g))
        for _, g in T.groupby(pd.qcut(T.p1, 5))
    ]
    I = T[(T.s_lig == PL) & T.ext].drop_duplicates("player_id")
    lmv = np.log(I.mv)
    R["do_pl"] = dict(
        n=len(I),
        auc=float(auc(I.sh >= 0.5, I.p1)),
        auc_wartosc=float(auc(I.sh >= 0.5, lmv.fillna(lmv.median()))),
        trafnosc=[
            dict(p=float(g.p1.mean()), obs=float((g.sh >= 0.5).mean()), n=len(g))
            for _, g in I.groupby(pd.qcut(I.p1, 3))
        ],
    )
    Z = pd.concat(Z)
    lv = lambda z: dict(
        n=len(z),
        r=float(z.pc.corr(z.oc)),
        p=float(z.pc.mean()),
        obs=float(z.oc.mean()),
        pokrycie=float(z.in80.mean()),
    )
    R["poziom"] = {
        n: lv(Z[q])
        for n, q in {
            "wszyscy": Z.t.notna(),
            "do 21": Z.age < 21,
            "awans": Z.dL > 0.15,
            "do Ekstraklasy": Z.s_lig == PL,
        }.items()
    }
    R["sd"] = float(np.mean(sds))
    b = pd.DataFrame(BE, columns=["l", "p", "y", "ls"])
    lo = np.log(b.p / (1 - b.p)).values.reshape(-1, 1)
    k = LogisticRegression(C=1e6).fit(lo, b.y)
    b["q"] = k.predict_proba(lo)[:, 1]
    e = b[b.l == PL]
    R["lepszy"] = dict(
        n=len(b),
        auc=float(auc(b.y, b.p)),
        n_pl=len(e),
        auc_pl=float(auc(e.y, e.p)),
        kos=float(k.coef_[0][0]),
        stala=float(k.intercept_[0]),
        lsd=float(b.ls.mean()),
        progi=[
            dict(p=float(g.q.mean()), obs=float(g.y.mean()), n=len(g))
            for _, g in b.groupby(pd.qcut(b.q, 5))
        ],
        pl=[
            dict(p=float(g.q.mean()), obs=float(g.y.mean()), n=len(g))
            for _, g in e.groupby(pd.qcut(e.q, 3))
        ],
    )
    print("LEPSZY", R["lepszy"])
    K = pd.DataFrame(KN, columns=["age", "lig", "up", "y", "rise", "yr"])
    kn = lambda z: dict(
        n=len(z),
        up=float(z.up.mean()),
        up_obs=float(z.y.mean()),
        rise=float(z.rise[z.yr.notna()].mean()),
        rise_obs=float(z.yr.mean()),
        auc_up=float(auc(z.y.astype(int), z.up)),
        auc_rise=float(auc(z.yr.dropna(), z.rise[z.yr.notna()])),
    )
    R["podobni"] = {"wszyscy": kn(K), "do 21": kn(K[K.age < 21]), "Ekstraklasa": kn(K[K.lig == PL])}
    # ceny graczy, ktorzy wchodzili do kazdej ligi w ostatnich 2 latach; test: czy srodkowe 80% z poprzednich 2 lat obejmuje kolejnych
    W = S[S.s_team.notna() & (S.s_lig != S.lig) & S.mv.notna()]
    B = []
    for c, _ in CUT:
        a = W[(W.t < c) & (W.t >= pd.Timestamp(c) - pd.Timedelta(days=740))]
        b = W[W.t == c]
        q = a.groupby("s_lig").mv.quantile([0.1, 0.9]).unstack()
        n = a.groupby("s_lig").size()
        b = b[b.s_lig.map(n) >= 25]
        B.append(
            pd.DataFrame(
                dict(
                    age=b.age,
                    i=(b.mv >= b.s_lig.map(q[0.1])) & (b.mv <= b.s_lig.map(q[0.9])),
                    up=b.mv > b.s_lig.map(q[0.9]),
                )
            )
        )
    B = pd.concat(B)
    R["ceny"] = dict(
        n=len(B),
        pokrycie=float(B.i.mean()),
        powyzej=float(B.up.mean()),
        pokrycie_21=float(B.i[B.age < 21].mean()),
        powyzej_21=float(B.up[B.age < 21].mean()),
    )
    w = W[W.t >= NOW - pd.Timedelta(days=912)].drop_duplicates(["player_id", "s_team"])
    R["wejscia"] = {str(int(a)): sorted(int(v) for v in b.mv) for a, b in w.groupby("s_lig")}
    # modele koncowe: poziom taki sam jak w cur.pkl
    cur = pd.read_pickle(E / "cur.pkl")
    cur = cur.drop(columns=[c for c in ("sq365", "sq120", "in365", "in120") if c in cur])
    last = S[S.t == S.t.max()].drop_duplicates("player_id").set_index("player_id")
    for c in ("sq365", "sq120", "in365", "in120"):
        cur[c] = cur.player_id.map(last[c])
    lv_, _ = add_level(S, NOW + pd.Timedelta(days=370))
    D["lvl"] = lv_.reindex(D.index)
    m = fit(D[D.t <= C_.PELNE])
    past = fX(D)[["rel", "dabs", "in120", "age"]].assign(pg=D.pg, sh=D.sh, ext=D.ext, t=D.t)
    past = past[past.t <= C_.PELNE].dropna().reset_index(drop=True)
    typ = {}
    for l, d in tm.groupby("c"):
        d = d.sort_values()
        typ[int(l)] = (int(d.index[len(d) // 2][1]), float(d.iloc[len(d) // 2]))
    ty = pd.read_parquet(E / "teams.parquet")
    ty["y"] = ty.season.str[:4].astype(int)
    ts = (
        ty.sort_values("y")
        .drop_duplicates(["competition_id", "team_id"], keep="last")
        .set_index(["competition_id", "team_id"])
        .strength
    )
    RV = rivals(cur)
    t, lvv = typ[PL]
    C = cur.assign(s_L=0.0, s_team=t, s_lig=PL, d_ts=float(ts.get((PL, t), 0.0)), c_lv=lvv)
    ok = (cur.mins >= 450) & cur.mv.notna() & (cur.lig != PL)
    cur["ppl"] = np.nan
    # poziom zagranicznych na tle Ekstraklasy: z niepewnoscia przelozenia, tak jak sprawdzono na dawnych transferach
    # Ile zmienia sie ocena na kazda bramke roznicy sily lig: gracze idacy w dol i w gore daja ten sam wynik (ok. 0,09), wiec to nie efekt tego, kto zmienia lige.
    # Model regresji (mz) splaszczal roznice, bo opisuje tylko tych, ktorzy naprawde odeszli; zostaje do porownan z konkretnym graczem, gdzie jest skalibrowany
    s = cur.mins >= 450
    base = cur[(cur.lig == PL) & s]
    w = S.assign(lvl=lv_)
    w = w[
        w.s_team.notna()
        & (w.s_lig != w.lig)
        & (w.mins >= 450)
        & w.y_z.notna()
        & (w.y_n >= 6)
        & (w.pg != "GK")
    ]
    q_ = skala(w)
    ks = q_["na_gola"]
    zc = np.array(SK_)
    b_ = np.polyfit(zc[:, 0], zc[:, 1], 1)
    R["skala"] = {
        **q_,
        "po": [float(b_[1]), float(b_[0])],
        "n_po": len(zc),
        "progi": [
            dict(p=float(zc[k_, 0].mean()), obs=float(zc[k_, 1].mean()), n=int(k_.sum()))
            for k_ in [
                (zc[:, 0] > x0) & (zc[:, 0] <= x1)
                for x0, x1 in ((0, 30), (30, 50), (50, 70), (70, 85), (85, 100))
            ]
        ],
    }
    for c in ("pct_mkt", "mk_lo", "mk_hi"):
        cur[c] = np.nan
    for g in G:
        i = cur.index[(cur.pg == g) & s & (cur.lig != PL)]
        r = base[base.pg == g]
        z = (cur.lvl[i] + ks * cur.L[i]).values
        f = lambda v: np.clip(
            norm.cdf((v[:, None] - r.lvl.values[None]) / r.lsd.values[None]).mean(1) * 100, 1, 99
        )
        sd_ = np.hypot(cur.lsd[i].values, 0.03 * cur.L[i].abs().values)
        cur.loc[i, "pct_mkt"] = f(z)
        cur.loc[i, "mk_lo"] = f(z - 1.28 * sd_)
        cur.loc[i, "mk_hi"] = f(z + 1.28 * sd_)
    print("SKALA", R["skala"])
    cur.loc[ok, "ppl"] = prob(m, compete(C[ok], RV))[:, 1]
    R["base"] = {str(int(h * 100)): float((D.sh[D.ext] >= h).mean()) for h in TH}
    R["zakres"] = {c: [float(v) for v in past[c].quantile([0.02, 0.98])] for c in ("rel", "dabs")}
    cur.to_pickle(E / "cur.pkl")
    pickle.dump(dict(m=m, past=past, typ=typ), open(E / "minutes.pkl", "wb"))
    json.dump(R, open(E / "minutes_report.json", "w"), ensure_ascii=False, indent=1)
    print(
        json.dumps(
            {k: v for k, v in R.items() if k != "wejscia"}, ensure_ascii=False, default=float
        )[:6000]
    )
    print("ppl", cur.ppl.describe().round(2).to_dict())


if __name__ == "__main__":
    main()
