"""Krok 4: migawki. Cechy tylko z 365 dni PRZED data, wyniki z 365 dni PO dacie. 28 lig."""

from .base import *

DATES = C_.SNAP
PER = [
    "goals",
    "xg_non_penalty",
    "xa",
    "total_shots",
    "touches_in_opposition_box",
    "chances_created",
    "dribbles_succeeded",
    "passes_into_final_third",
    "passes_completed",
    "long_balls_completed",
    "crosses_completed",
    "tackles",
    "interceptions",
    "recoveries",
    "clearances",
    "aerial_duels_won",
    "duels_won",
    "dispossessed",
    "was_fouled",
    "dribbled_past",
    "touches",
    "saves",
    "goals_prevented",
    "high_claims",
]
RAT = {
    "pass_acc": ("passes_completed", "passes_completed_total", 40),
    "aer": ("aerial_duels_won", "aerial_duels_won_total", 12),
    "duel": ("duels_won", "duels_all", 25),
    "drib": ("dribbles_succeeded", "dribbles_succeeded_total", 10),
    "longp": ("long_balls_completed", "long_balls_completed_total", 15),
    "savep": ("saves", "sot", 15),
}


def load():
    x = pd.read_parquet(E / "pm.parquet")
    r = pd.read_parquet(E / "rated.parquet", columns=["match_id", "player_id", "adj", "z", "w"])
    x = x.merge(r, on=["match_id", "player_id"], how="left")
    x["is_starter"] = x.is_starter.astype(float)
    x = x.sort_values(["date", "match_id"], kind="stable").reset_index(
        drop=True
    )  # 'last' ma znaczyc ostatni mecz, nie ostatni wiersz pliku
    x["duels_all"] = x.duels_won.fillna(0) + x.duels_lost.fillna(0)
    x["sot"] = x.saves.fillna(0) + x.goals_conceded.fillna(0).where(x.pg == "GK", 0)
    x["has_xg"] = x.match_id.map(x.groupby("match_id").xg_non_penalty.max().notna())
    x["xgmin"] = x.minutes * x.has_xg
    return x


def feats(x, sm, M, V, t, TS, LG):
    a = x[(x.date < t) & (x.date >= t - pd.Timedelta(days=365))].copy()
    d = (t - a.date).dt.days.values
    f = a.groupby("player_id")
    o = f.agg(
        name=("name", "last"),
        team_id=("team_id", "last"),
        lig=("competition_id", "last"),
        pg=("pg", "last"),
        mins=("minutes", "sum"),
        apps=("match_id", "size"),
        starts=("is_starter", "sum"),
        last=("date", "max"),
        xgmin=("xgmin", "sum"),
        nlig=("competition_id", "nunique"),
    )
    w = a.w.fillna(0).values
    z = a.z.fillna(0).values
    for nm, h in (("z365", 400), ("z120", 90), ("z45", 35)):
        k = w * np.exp(-np.log(2) * d / h)
        o[nm] = pd.Series(k * z).groupby(a.player_id.values).sum() / (
            pd.Series(k).groupby(a.player_id.values).sum() + 4
        )
        o["n" + nm] = pd.Series(k).groupby(a.player_id.values).sum()
    o["zsd"] = a.groupby("player_id").z.std()
    o["m120"] = a.minutes.where(d <= 120, 0).groupby(a.player_id).sum()
    # udzial w minutach druzyny, ostatnie 365 i 120 dni
    H = pd.concat(
        [
            M[["match_id", "date", "home_id"]].rename(columns={"home_id": "t"}),
            M[["match_id", "date", "away_id"]].rename(columns={"away_id": "t"}),
        ]
    )
    H = H[(H.date < t) & (H.date >= t - pd.Timedelta(days=365))]
    o["tm365"] = o.team_id.map(H.groupby("t").size())
    o["tm120"] = o.team_id.map(H[H.date >= t - pd.Timedelta(days=120)].groupby("t").size())
    o["share"] = (o.mins / (o.tm365 * 90)).clip(upper=1)
    o["share120"] = (o.m120 / (o.tm120 * 90)).clip(upper=1)
    S = f[
        [c for c in PER if c in a]
        + [
            "duels_all",
            "sot",
            "passes_completed_total",
            "aerial_duels_won_total",
            "dribbles_succeeded_total",
            "long_balls_completed_total",
        ]
    ].sum()
    gk = [o.lig, o.pg]
    big = o.mins >= 450
    for c in PER:
        den = (o.xgmin if c in ("xg_non_penalty", "xa") else o.mins) / 90
        v = S[c]
        key = lambda s: s.groupby(gk).transform("sum")
        mu = key(v.where(big, 0)) / key(den.where(big, 0))
        e = (v + 6 * mu) / (den + 6)
        e = e.where(den >= 3)
        m_ = e.where(big).groupby(gk).transform("mean")
        s_ = e.where(big).groupby(gk).transform("std")
        o["p_" + c] = ((e - m_) / (s_ + 1e-6)).clip(-4, 4)
        o["r_" + c] = v / den.where(den > 0)
    for c, (n, q, k) in RAT.items():
        mu = S[n].where(big, 0).groupby(gk).transform("sum") / S[q].where(big, 0).groupby(
            gk
        ).transform("sum")
        e = (S[n] + k * mu) / (S[q] + k)
        m_ = e.where(big).groupby(gk).transform("mean")
        s_ = e.where(big).groupby(gk).transform("std")
        o["p_" + c] = ((e - m_) / (s_ + 1e-6)).clip(-4, 4)
        o["r_" + c] = S[n] / S[q].where(S[q] > 0)
    s = sm[(sm.date < t) & (sm.date >= t - pd.Timedelta(days=370))].sort_values("date")
    l = s.groupby("player_id").agg(
        country=("country", "last"), sname=("name", "last"), steam=("team", "last")
    )
    o = o.join(l)
    o["age"] = (t - sm.attrs["born"].reindex(o.index)).dt.days / 365.25
    inj = (
        s[(s.role == "unavailable") & s.unav.astype(str).str.contains("njur")]
        .groupby("player_id")
        .size()
    )
    o["inj"] = o.index.map(inj).fillna(0)
    o["injshare"] = (o.inj / o.tm365).clip(upper=1)
    o["mv"] = mvat(V, t, -150, 3, o.index)
    o["mv_prev"] = mvat(V, t - pd.Timedelta(days=365), -70, 120, o.index)
    o["mv6"] = mvat(V, t - pd.Timedelta(days=182), -60, 60, o.index)
    o["L"] = o.lig.map(LG)
    o["ts"] = [TS.get(k, 0.0) for k in zip(o.lig, o.team_id)]
    o["abs"] = o.L + o.ts
    return o


def mvat(V, t, lo, hi, idx):
    v = V[(V.date >= t + pd.Timedelta(days=lo)) & (V.date <= t + pd.Timedelta(days=hi))]
    v = v.assign(k=(v.date - t).abs()).sort_values("k").drop_duplicates("player_id")
    return v.set_index("player_id").value.reindex(idx)


def outs(x, M, V, t, o, LG, TS):
    end = min(t + pd.Timedelta(days=365), NOW)
    b = x[(x.date >= t) & (x.date < end)]
    o["hor"] = (end - t).days
    q = (
        b.groupby(["player_id", "team_id", "competition_id"])
        .agg(m=("minutes", "sum"), d=("date", "min"))
        .reset_index()
        .sort_values("m")
        .drop_duplicates("player_id", keep="last")
        .set_index("player_id")
    )
    o["n_team"] = q.team_id
    o["n_lig"] = q.competition_id
    o["y_min"] = b.groupby("player_id").minutes.sum()
    o["y_min"] = o.y_min.fillna(0)
    H = pd.concat(
        [
            M[["date", "home_id"]].rename(columns={"home_id": "t"}),
            M[["date", "away_id"]].rename(columns={"away_id": "t"}),
        ]
    )
    H = H[(H.date >= t) & (H.date < end)].groupby("t").size()
    o["y_share"] = (o.y_min / (o.n_team.fillna(o.team_id).map(H) * 90)).clip(upper=1)
    k = b.w.fillna(0)
    zz = (k * b.z.fillna(0)).groupby(b.player_id).sum()
    n = k.groupby(b.player_id).sum()
    o["y_z"] = (zz / n).where(n >= 5)
    o["y_n"] = n
    o["y_mv"] = mvat(V, t + pd.Timedelta(days=365), -60, 60, o.index)
    o["n_L"] = o.n_lig.map(LG)
    o["n_ts"] = [TS.get(z, np.nan) for z in zip(o.n_lig, o.n_team)]
    return o


def main():
    x = load()
    M = pd.read_parquet(E / "matches.parquet")
    M["date"] = pd.to_datetime(M.date)
    sm = pd.read_parquet(E / "squad_match.parquet").merge(M[["match_id", "date"]], on="match_id")
    # data urodzenia: profil albo przedzial zgodny z wiekiem w kolejnych meczach (srodek)
    a = sm[sm.age.notna()]
    lo = (a.date - pd.to_timedelta((a.age + 1) * 365.25, unit="D")).groupby(a.player_id).max()
    hi = (a.date - pd.to_timedelta(a.age * 365.25, unit="D")).groupby(a.player_id).min()
    born = lo + (hi - lo) / 2
    pr = (
        pd.read_parquet(E / "profiles.parquet")
        .drop_duplicates("player_id")
        .set_index("player_id")
        .born
    )
    pr = pr[pr.str[:4].between("1975", "2013")]
    pr = pd.to_datetime(pr, errors="coerce").dropna().astype("datetime64[ns]")
    born = born.astype("datetime64[ns]")
    ch = (born.reindex(pr.index) - pr).dt.days.abs() / 365
    print(
        "blad wieku z przedzialu (lata): mediana",
        ch.median().round(2),
        "p95",
        ch.quantile(0.95).round(2),
        "n",
        ch.notna().sum(),
    )
    born = pr.combine_first(born)
    sm.attrs["born"] = born
    born.rename("born").to_frame().to_parquet(E / "born.parquet")
    V = pd.read_parquet(E / "values.parquet")[["player_id", "date", "value"]]
    V["date"] = pd.to_datetime(V.date)
    v2 = sm[sm.mv.notna() & (sm.mv > 0)][["player_id", "date", "mv"]].rename(
        columns={"mv": "value"}
    )
    cmp = V.merge(
        v2.assign(m=v2.date.dt.to_period("M")).drop(columns="date"),
        left_on=["player_id", V.date.dt.to_period("M")],
        right_on=["player_id", "m"],
        suffixes=("_hist", "_mecz"),
    )
    q = np.log(cmp.value_hist / cmp.value_mecz)
    print(
        "historia z profilu vs wycena z dnia meczu: mediana",
        np.exp(q.median()).round(2),
        "odsetek roznic >20%",
        (q.abs() > 0.18).mean().round(2),
        "wg roku",
        (q.abs() > 0.18).groupby(cmp.m.dt.year).mean().round(2).to_dict(),
    )
    V = v2  # modele widza tylko wyceny znane w danym dniu
    LG = pd.read_parquet(E / "leagues.parquet").set_index("id").L
    TT = pd.read_parquet(E / "teams.parquet")
    TT["y"] = TT.season.str[:4].astype(int)
    R = []
    for d in DATES:
        t = pd.Timestamp(d)
        yy = t.year if t.month >= 9 else t.year - 1
        pre = {
            (c, k): v
            for c, k, v in TT[(TT.y == yy) | ((TT.y == yy) & (TT.season.str.len() == 4))][
                ["competition_id", "team_id", "strength"]
            ].itertuples(index=False)
        }
        pre = {
            **{
                (c, k): v
                for c, k, v in TT[TT.y == yy - 1][
                    ["competition_id", "team_id", "strength"]
                ].itertuples(index=False)
            },
            **pre,
        }
        nx = {
            (c, k): v
            for c, k, v in TT[TT.y == (t.year if t.month >= 7 else t.year - 1)][
                ["competition_id", "team_id", "strength"]
            ].itertuples(index=False)
        }
        o = outs(x, M, V, t, feats(x, sm, M, V, t, pre, LG), LG, nx)
        o["t"] = t
        R.append(o.reset_index())
        print(
            d,
            len(o),
            "wiek",
            o.age.notna().mean().round(2),
            "mv",
            o.mv.notna().mean().round(2),
            "y_mv",
            o.y_mv.notna().mean().round(2),
            "PL",
            (o.lig == PL).sum(),
        )
    pd.concat(R).to_parquet(E / "snap.parquet")


if __name__ == "__main__":
    main()
