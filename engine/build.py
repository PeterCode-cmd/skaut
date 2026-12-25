"""Krok 7: gotowe dane panelu. Modele uczone na wszystkich zakonczonych migawkach; kazdy procent sprawdzony wczesniej poza proba."""

from .base import *
from .m_level import fit as lfit, pred as lpred, X_
from .m_market import *
import pickle
from scipy.stats import norm

STRONG = C_.PELNE
ROK = STRONG - pd.DateOffset(years=1)
POL = C_._t(C_.CUT[0][0]) if C_._t(C_.CUT[0][0]) < STRONG else STRONG - pd.DateOffset(months=6)


def two(a, y):
    return lr_().fit(a, y), HC(max_iter=110, max_leaf_nodes=8, min_samples_leaf=70, **KW).fit(a, y)


lr_ = lambda: make_pipeline(
    SimpleImputer(keep_empty_features=True),
    StandardScaler(),
    LogisticRegression(C=0.1, max_iter=2000),
)
pp = lambda m, b: (m[0].predict_proba(b)[:, 1] + m[1].predict_proba(b)[:, 1]) / 2


def uX(S):
    X = pd.DataFrame(
        dict(age=S.age, age2=(S.age - 23).clip(lower=0) ** 2, L=S.L, ts=S.ts, share=S.share)
    )
    X[["g" + a for a in G[1:]]] = np.column_stack([(S.pg == a) * 1.0 for a in G[1:]])
    return X.assign(
        lvl=S.lvl,
        z365=S.z365,
        z120=S.z120,
        share120=S.share120,
        **{c: S[c] for c in PRO[:6]},
        lmv=np.log(S.mv),
        na=S.mv.isna() * 1.0,
    )


UG = {
    "Wiek": ["age", "age2"],
    "Gra i forma": ["lvl", "z365", "z120"] + PRO[:6],
    "Minuty": ["share", "share120"],
    "Wartość rynkowa": ["lmv", "na"],
    "Drużyna i liga": ["L", "ts"],
    "Pozycja": ["g" + a for a in G[1:]],
}


def tX(S):
    X = S[["lvl", "z365", "dL", "ts", "d_ts", "age", "share"]].copy()
    X["age2"] = (S.age - 26) ** 2
    for a in G[1:]:
        X["g" + a] = (S.pg == a) * 1.0
    return X


def contrib(m, X, GR):
    Z = m[0][:-1].transform(X) * m[0][-1].coef_[0]
    Z = pd.DataFrame(Z, columns=X.columns, index=X.index)
    return pd.DataFrame({k: Z[c].sum(axis=1) for k, c in GR.items()})


def main():
    S = pd.read_parquet(E / "snap2.parquet")
    R = json.load(open(E / "market_report.json"))
    tm = pd.read_parquet(E / "team_mv.parquet").set_index(["c", "t"]).lv
    lm = tm.groupby("c").mean()
    S["c_lv"] = [tm.get(k, np.nan) for k in zip(S.s_lig, S.s_team)]
    S["c_lv"] = S.c_lv.fillna(S.s_lig.map(lm) - 0.2)
    S["dL"] = S.s_L - S.L
    S["up"] = ((S.s_L - S.L >= 0.15) & (S.s_team != S.team_id)).astype(int)
    S["out"] = ((S.s_lig != S.lig) & (S.up == 0)).astype(int)
    S["reg"] = (S.y_share >= 0.5).astype(int)
    src = (S.mins >= 450) & ~S.lig.isin(TOPL)
    mvd = S.s_team.notna() & (S.s_lig != S.lig) & (S.mins >= 300)
    full = S.t <= STRONG

    def level(cut):
        l, M = add_level(S, cut)
        Z = S.copy()
        Z["lvl"] = l
        Z["fair"] = np.nan
        for t in Z.t.unique():
            i = Z.t == t
            if Z[i].mv.notna().sum() > 500:
                Z.loc[i, "fair"] = fair(Z[i])[0]
        return Z, M

    # --- dodatkowe testy: odejscie bez awansu, przedzialy po kalibracji, transfery DO Ekstraklasy
    Z, _ = level(STRONG)
    a, b = Z[src & (Z.t <= ROK)], Z[src & (Z.t == STRONG)]
    m = two(uX(a), a.out)
    p = pd.Series(pp(m, uX(b)), index=b.index)
    q = b.lig == PL
    R["out"] = dict(
        auc=float(auc(b.out, p)),
        auc_pl=float(auc(b.out[q], p[q])),
        base_pl=float(b.out[q].mean()),
        n_pl=int(q.sum()),
    )
    Q = [0.1, 0.25, 0.5, 0.75, 0.9]
    y = lambda q: np.log(q.y_mv / q.mv).clip(-2.5, 2.5)
    ok = Z.mv.notna() & Z.y_mv.notna() & (Z.mv > 30000) & (Z.mins >= 300)
    qf = lambda d: [
        HR(
            loss="quantile", quantile=k, max_iter=140, max_leaf_nodes=10, min_samples_leaf=80, **KW
        ).fit(gr_X(d), y(d))
        for k in Q
    ]
    qp = lambda M, d: np.sort(np.column_stack([m.predict(gr_X(d)) for m in M]), axis=1)

    def widen(M, d):
        q = qp(M, d)
        yy = y(d).values
        mid = q[:, 2]
        r = np.maximum((yy - mid) / (q[:, 4] - mid + 1e-3), (mid - yy) / (mid - q[:, 0] + 1e-3))
        return float(np.quantile(r, 0.8)), float(np.median(yy - mid))

    M0 = qf(Z[ok & (Z.t <= ROK)])
    k, sh = widen(M0, Z[ok & (Z.t == POL)])
    d = Z[ok & (Z.t == STRONG)]
    d_ = d
    q0 = qp(M0, d)
    mid = q0[:, 2]
    lo, hi = mid - k * (mid - q0[:, 0]), mid + k * (q0[:, 4] - mid)
    yy = y(d).values
    pl = (d.lig == PL).values
    cv = (yy >= lo) & (yy <= hi)
    R["growth"]["po_kalibracji"] = dict(
        szerokosc=k, cover80=float(cv.mean()), cover80_pl=float(cv[pl].mean()), n_pl=int(pl.sum())
    )
    # --- modele koncowe
    F, ML = level(NOW + pd.Timedelta(days=370))
    cur = F[(F.t == F.t.max())].copy()
    full = F.t <= STRONG
    mu = two(uX(F[src & full]), F[src & full].up)
    mo = two(uX(F[src & full]), F[src & full].out)
    d = F[mvd & F.y_z.notna() & (F.t <= C_._t(C_.CUT[-1][0]))]
    from sklearn.linear_model import Ridge

    mz = make_pipeline(SimpleImputer(), StandardScaler(), Ridge(200)).fit(tX(d), d.y_z)
    R["przeklad"] = dict(zip(tX(d).columns, mz[-1].coef_.round(3).tolist()))
    k_pl, _ = widen(M0, d_[d_.lig == PL])
    k_all, _ = widen(M0, d_)
    R["growth"]["szerokosc_koncowa"] = dict(pl=k_pl, all=k_all)
    ok = F.mv.notna() & F.y_mv.notna() & (F.mv > 30000) & (F.mins >= 300)
    MG = qf(F[ok & full])
    # wartosc dzis: swiezy profil albo ostatni sklad
    H = pd.read_parquet(E / "values.parquet")
    H["date"] = pd.to_datetime(H.date)
    h = H.sort_values("date").drop_duplicates("player_id", keep="last").set_index("player_id")
    h = h[h.date >= C_.ILE(114)]
    cur["value"] = cur.player_id.map(h.value).where(lambda v: v > 0).fillna(cur.mv)
    cur["mv"] = cur.mv.fillna(cur.value)
    s = cur.mins >= 450
    known = ~cur.lig.isin(TOPL)
    cur["up"] = np.where(known, pp(mu, uX(cur)), np.nan)
    cur["out"] = np.where(known, pp(mo, uX(cur)), np.nan)
    # poza zakresem lig, na ktorych model sie uczyl, nie podajemy szansy
    c = contrib(mu, uX(cur), UG)
    cb = c[(cur.lig == PL) & s].mean()
    q = qp(MG, cur[cur.mv.notna() & (cur.mins >= 300)])
    mid = q[:, 2]
    ix = cur.index[cur.mv.notna() & (cur.mins >= 300)]
    kk = np.where(cur.loc[ix].lig == PL, k_pl, k_all)
    gq = pd.DataFrame(
        np.column_stack(
            [
                mid - kk * (mid - q[:, 0]),
                mid - kk * (mid - q[:, 1]),
                mid,
                mid + kk * (q[:, 3] - mid),
                mid + kk * (q[:, 4] - mid),
            ]
        ),
        index=ix,
    )
    # wklad statystyk w poziom
    names = {
        "p_goals": "gole",
        "p_xg_non_penalty": "xG bez karnych",
        "p_xa": "xA",
        "p_total_shots": "liczba strzałów",
        "p_touches_in_opposition_box": "kontakty w polu karnym",
        "p_chances_created": "kreowanie szans",
        "p_dribbles_succeeded": "udane dryblingi",
        "p_passes_into_final_third": "podania w tercję ataku",
        "p_passes_completed": "liczba celnych podań",
        "p_long_balls_completed": "długie podania",
        "p_crosses_completed": "celne dośrodkowania",
        "p_tackles": "odbiory",
        "p_interceptions": "przechwyty",
        "p_recoveries": "odzyskane piłki",
        "p_clearances": "wybicia",
        "p_aerial_duels_won": "pojedynki powietrzne",
        "p_duels_won": "wygrane pojedynki",
        "p_dispossessed": "straty",
        "p_was_fouled": "wywalczone faule",
        "p_dribbled_past": "dawanie się minąć",
        "p_touches": "udział w grze",
        "p_saves": "interwencje",
        "p_goals_prevented": "uratowane gole",
        "p_high_claims": "gra na przedpolu",
        "p_pass_acc": "celność podań",
        "p_aer": "skuteczność w powietrzu",
        "p_duel": "skuteczność w pojedynkach",
        "p_drib": "skuteczność dryblingu",
        "p_longp": "celność długich podań",
        "p_savep": "skuteczność interwencji",
        "z365": "oceny z ostatniego roku",
        "z120": "oceny z ostatnich 4 miesięcy",
        "z45": "oceny z ostatnich 6 tygodni",
        "share": "regularność gry",
        "share120": "minuty w ostatnich miesiącach",
        "ts": "siła drużyny",
        "age": "wiek",
        "age2": "wiek",
        "lt": "wielkość próby",
    }
    why = {}
    for g in G:
        dd = cur[(cur.pg == g) & s]
        mm, cc = ML[g]
        Zc = pd.DataFrame(
            mm[:-1].transform(X_(dd, "all")[cc]) * mm[-1].coef_, columns=cc, index=dd.index
        )
        cf = dict(zip(cc, mm[-1].coef_))
        Zc = Zc.drop(
            columns=[
                c
                for c in cc
                if c.startswith("p_")
                and (cf[c] < 0) != (c in ("p_dispossessed", "p_dribbled_past"))
            ]
        )  # tylko wplywy zgodne z intuicja; reszta to korekty miedzy skorelowanymi miarami
        Zc = Zc - Zc[dd.lig == PL].mean()
        Zc["age"] = Zc.age + Zc.age2
        Zc = Zc.drop(columns=["age2", "lt"])
        for i, r in Zc.iterrows():
            o = r.sort_values()
            why[i] = [[names[a], round(float(v), 3)] for a, v in list(o.iloc[::-1].items())[:4]] + [
                [names[a], round(float(v), 3)] for a, v in list(o.items())[:3]
            ]
    # stabilnosc poziomu -> przedzial 80%
    a, b = F[(F.t == C_._t(C_.CUT[-1][0])) & (F.mins >= 450)].set_index("player_id"), cur[
        s
    ].set_index("player_id")
    j = a.join(b[["lvl", "mins", "lig"]], rsuffix="2", how="inner")
    j = j[j.lig == j.lig2]
    dl = j.lvl2 - j.lvl
    sd = dl.groupby(pd.cut(j.mins2, [0, 900, 1500, 2200, 9999])).std() / np.sqrt(2)
    print("niepewnosc poziomu wg minut", sd.round(3).to_dict())
    # niepewnosc PRAWDZIWEGO poziomu: blad prognozy na przyszlych meczach minus szum samych ocen; im mniej minut, tym szerzej
    E_ = []
    for te in [c_ for c_, _ in C_.CUT]:
        l, _ = add_level(S, pd.Timestamp(te))
        d = S[(S.t == te) & S.y_z.notna() & (S.mins >= 450) & (S.y_n >= 6)].copy()
        d["e"] = d.y_z - l[d.index]
        d["e"] -= d.groupby(["pg", "lig"]).e.transform("median")
        E_.append(d.assign(te=te))
    E_ = pd.concat(E_)
    E_["nv"] = E_.groupby("pg").zsd.transform("median") ** 2 / E_.y_n
    E_["gk"] = E_.pg == "GK"
    BN = [0, 1000, 1500, 2200, 9999]
    E_["b"] = pd.cut(E_.mins, BN, labels=False)

    def width(d):
        w = {}
        for gk in (False, True):
            q = d[d.gk == gk]
            v = q.groupby("b").apply(lambda k: np.sqrt(max((k.e**2 - k.nv).mean(), 0.05**2)))
            w[gk] = np.maximum.accumulate(
                np.maximum(v.reindex(range(4)).ffill().values, v.mean())[::-1]
            )[::-1] * (1 if gk else np.array([1.25, 1.12, 1.0, 0.92]))
        return w

    W0 = width(E_[E_.te != C_.CUT[-1][0]])
    q = E_[E_.te == C_.CUT[-1][0]]
    zz = q.e.abs() / np.sqrt(np.array([W0[a][b] ** 2 for a, b in zip(q.gk, q.b)]) + q.nv)
    R["przedzial"] = dict(
        pokrycie=float((zz <= 1.28).mean()),
        pokrycie_pl=float((zz[q.lig == PL] <= 1.28).mean()),
        n=len(q),
        n_pl=int((q.lig == PL).sum()),
    )
    W = width(E_)
    print("niepewnosc", W, R["przedzial"])
    cur["lsd"] = [
        W[a == "GK"][int(b)]
        for a, b in zip(cur.pg, pd.cut(cur.mins.clip(1, 9998), BN, labels=False))
    ]
    # poziom po przelozeniu na Ekstraklase (typowy klub) i szansa regularnej gry
    X = cur.assign(s_L=0.0, s_lig=PL, dL=0.0 - cur.L, d_ts=0.0, c_lv=lm[PL])
    cur["zpl"] = np.where(cur.lig == PL, np.nan, mz.predict(tX(X)))
    base = cur[(cur.lig == PL) & s]
    cur["pct"] = np.nan
    cur["pct_own"] = np.nan
    for g in G:
        i = (cur.pg == g) & s
        PC = lambda r: (
            lambda v: np.clip(
                norm.cdf(
                    (np.asarray(v, float)[:, None] - r.lvl.values[None]) / r.lsd.values[None]
                ).mean(1)
                * 100,
                1,
                99,
            )
        )
        P_ = PC(base[base.pg == g])
        cur.loc[i, "pct"] = np.where(cur[i].lig == PL, P_(cur[i].lvl), np.nan)
        cur.loc[i, "lo"] = np.where(cur[i].lig == PL, P_(cur[i].lvl - 1.28 * cur[i].lsd), np.nan)
        cur.loc[i, "hi"] = np.where(cur[i].lig == PL, P_(cur[i].lvl + 1.28 * cur[i].lsd), np.nan)

        for _, o in cur[i].groupby("lig"):
            cur.loc[o.index, "pct_own"] = PC(o)(o.lvl)
    # forma: ostatnie 8 wystepow wobec reszty roku
    rt = pd.read_parquet(E / "rated.parquet", columns=["player_id", "date", "z", "w", "minutes"])
    rt = rt[(rt.date >= NOW - pd.Timedelta(days=365)) & (rt.minutes >= 20)].sort_values("date")
    rt["k"] = rt.groupby("player_id").cumcount(ascending=False)
    f1 = rt[rt.k < 8].groupby("player_id").z.agg(["mean", "size"])
    f0 = rt[rt.k >= 8].groupby("player_id").z.agg(["mean", "std", "size"])
    f = f1.join(f0, lsuffix="1", rsuffix="0")
    f["t"] = (f["mean1"] - f["mean0"]) / (
        f["std"].fillna(0.7).clip(lower=0.4) * np.sqrt(1 / f["size1"] + 1 / f["size0"])
    )
    f.loc[(f["size1"] < 6) | (f["size0"] < 6), "t"] = np.nan
    cur["form_t"] = cur.player_id.map(f.t)
    cur["form_d"] = cur.player_id.map(f["mean1"] - f["mean0"])
    cur = cur.join(gq.add_prefix("q"))
    cur["gap"] = fairgap(cur[s]).reindex(cur.index) * float(
        np.clip(R["fair"]["domkniecie"], 0.2, 1)
    )
    # w rok domyka sie okolo polowy roznicy, wiec tylko tyle pokazujemy
    cur["fair"] = np.log(cur.mv) + cur.gap
    cur = cur.join(c.sub(cb).add_prefix("u_"))
    cur["why"] = pd.Series(why)
    # kwoty transferow
    T = pd.read_parquet(E / "transfers.parquet")
    T["date"] = pd.to_datetime(T.date).dt.tz_localize(None)
    mt = pd.read_parquet(E / "matches.parquet")
    pol = set(mt[mt.competition_id.isin([196, 197])].home_id) | set(
        mt[mt.competition_id.isin([196, 197])].away_id
    )
    T["pf"] = T.from_id.isin(pol)
    T["pt"] = T.to_id.isin(pol) | T.to_club.fillna("").str.contains(
        " II$|U1|Free|Retire|Without|No club"
    )
    H["m"] = H.date
    k = pd.merge_asof(
        T[T.fee > 0].sort_values("date"),
        H.sort_values("date")[["player_id", "date", "value"]],
        on="date",
        by="player_id",
        tolerance=pd.Timedelta(days=200),
    )
    k = k[k.value > 0]
    k["r"] = k.fee / k.value
    o = k[k.pf & ~k.pt & (k.date >= "2021-06-01")]
    i = k[~k.pf & k.pt & (k.date >= "2021-06-01")]
    R["kwoty"] = dict(
        sprzedaz=dict(
            n=len(o),
            q=[float(x) for x in o.r.quantile([0.1, 0.25, 0.5, 0.75, 0.9])],
            mediana=float(o.fee.median()),
            max=[
                dict(
                    name=r["name"],
                    to=r.to_club,
                    fee=float(r.fee),
                    mv=float(r.value),
                    rok=int(r.date.year),
                )
                for _, r in o.sort_values("fee", ascending=False).head(8).iterrows()
            ],
        ),
        zakup=dict(
            n=len(i),
            q=[float(x) for x in i.r.quantile([0.1, 0.25, 0.5, 0.75, 0.9])],
            mediana=float(i.fee.median()),
            p90=float(i.fee.quantile(0.9)),
        ),
    )
    # skad kluby Ekstraklasy biora graczy (ostatnie 3 lata) -> realnosc
    lg = mt[mt.date.astype(str) >= f"{C_.Y-2}-07-01"].sort_values("date")
    tl = {**dict(zip(lg.home_id, lg.competition_id)), **dict(zip(lg.away_id, lg.competition_id))}
    ek = set(mt[(mt.competition_id == 196) & (mt.date.astype(str) >= f"{C_.Y-3}-07-01")].home_id)
    inn = T[
        (T.date >= C_.TRZY) & T.to_id.isin(ek) & ~T.from_id.isin(pol) & ~T.loan.fillna(False)
    ].copy()
    inn["lig"] = inn.from_id.map(tl)
    v = pd.merge_asof(
        inn.sort_values("date"),
        H.sort_values("date")[["player_id", "date", "value"]],
        on="date",
        by="player_id",
        tolerance=pd.Timedelta(days=200),
    )
    R["skad"] = dict(
        n=len(inn),
        lig={LEAGUE[int(a)]: int(b) for a, b in inn.lig.value_counts().items()},
        mv_q=[float(x) for x in v.value.quantile([0.1, 0.5, 0.9, 0.97])],
    )
    json.dump(R, open(E / "market_report.json", "w"), ensure_ascii=False, indent=1)
    cur.to_pickle(E / "cur.pkl")
    pickle.dump(dict(lm=lm, tm=tm, mz=mz), open(E / "engine.pkl", "wb"))
    print({k: R[k] for k in ("out", "przeklad", "kwoty", "skad")})
    print(R["growth"]["po_kalibracji"])
    e = cur[(cur.lig == PL) & s]
    cols = [
        "name",
        "age",
        "pg",
        "mins",
        "pct",
        "lo",
        "hi",
        "form_t",
        "value",
        "fair",
        "up",
        "out",
        "q2",
    ]
    e = e.assign(fair=np.exp(e.fair))
    print(e.sort_values("up", ascending=False)[cols].head(15).round(2).to_string())
    print(e.sort_values("pct", ascending=False)[cols].head(12).round(2).to_string())
    print("srednie up/out PL", e.up.mean(), e.out.mean())


if __name__ == "__main__":
    main()
