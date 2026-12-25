"""Krok 11: styl gry i zwyczaje transferowe klubow Ekstraklasy. Wynik: data/engine/app/style.json
Pokazujemy tylko cechy, ktore powtarzaja sie z rundy na runde. Raport zapisuje tez, jak wiernie gracz zachowuje swoj sposob gry po zmianie klubu.
"""

from .base import *

K = {
    "pos": "Posiadanie piłki",
    "dir": "Gra długą piłką",
    "air": "Walka w powietrzu",
    "rec": "Odbiór piłki",
}


def main():
    c = [
        "match_id",
        "player_id",
        "team_id",
        "competition_id",
        "date",
        "touches",
        "passes_completed_total",
        "long_balls_completed_total",
        "aerial_duels_won_total",
        "tackles",
        "interceptions",
        "yellow_cards",
        "minutes",
        "pg",
    ]
    x = pd.read_parquet(E / "pm.parquet", columns=c)
    x["date"] = pd.to_datetime(x.date)
    y = x[(x.date >= C_.S1) & x.touches.notna()]
    g = (
        y.groupby(["competition_id", "match_id", "team_id", "date"])[
            [
                "touches",
                "passes_completed_total",
                "long_balls_completed_total",
                "aerial_duels_won_total",
                "tackles",
                "interceptions",
            ]
        ]
        .sum()
        .reset_index()
        .rename(
            columns={
                "passes_completed_total": "pt",
                "long_balls_completed_total": "lt",
                "aerial_duels_won_total": "at",
            }
        )
    )
    o = g.merge(g[["match_id", "team_id", "pt"]], on="match_id", suffixes=("", "_o"))
    o = o[o.team_id != o.team_id_o]
    o["pos"] = o["pt"] / (o["pt"] + o["pt_o"])
    o["dir"] = o["lt"] / o["pt"]
    o["air"] = o["at"] / o.touches
    o["rec"] = (o.tackles + o.interceptions) / o["pt_o"]
    o["r"] = np.where(o.date < C_._t(C_.Y, 1, 1), "a", np.where(o.date < C_.S0, "b", "c"))
    k = list(K)
    a = (
        o.groupby(["competition_id", "team_id", "r"])[k]
        .agg("mean")
        .join(o.groupby(["competition_id", "team_id", "r"]).size().rename("n"))
        .reset_index()
    )
    a = a[a.n >= 10]
    a[k] = a.groupby(["competition_id", "r"])[k].rank(pct=True)
    m = a[a.r == "a"].merge(a[a.r == "b"], on=["competition_id", "team_id"], suffixes=("", "_b"))
    st = {q: float(m[q].corr(m[q + "_b"])) for q in k}
    e = o[(o.competition_id == PL) & (o.date >= NOW - pd.Timedelta(days=365))]
    now = set(e[e.date >= C_.S0].team_id)
    q = e[e.team_id.isin(now)].groupby("team_id")[k].mean()
    rk = ((q.rank() - 0.5) / len(q) * 100).round()
    # czy gracz zabiera swoj styl do nowego klubu
    S = pd.read_parquet(E / "snap2.parquet")
    S = S[(S.mins >= 600) & (S.pg != "GK")]
    P_ = [
        "p_passes_completed",
        "p_pass_acc",
        "p_aerial_duels_won",
        "p_duel",
        "p_tackles",
        "p_interceptions",
        "p_dribbles_succeeded",
        "p_total_shots",
        "p_duels_won",
    ]
    Z = S[["player_id", "t", "team_id", "lig", "pg"] + P_].copy()
    Z[P_] = Z.groupby(["t", "lig", "pg"])[P_].rank(pct=True)
    A = Z.assign(k=Z.t.dt.to_period("M"))
    B = Z.assign(k=(Z.t - pd.Timedelta(days=365)).dt.to_period("M"))
    m = A.merge(B, on=["player_id", "k"], suffixes=("", "_b"))
    mv = m[m.team_id != m.team_id_b]
    pl = mv[(mv.lig != PL) & (mv.lig_b == PL)]
    gr = {
        "drybling": ["p_dribbles_succeeded"],
        "pojedynki": ["p_duels_won"],
        "gra w powietrzu": ["p_aerial_duels_won"],
        "strzały": ["p_total_shots"],
        "podania": ["p_passes_completed"],
        "odbiór": ["p_tackles"],
    }
    keep = {
        n: [
            round(float(np.mean([mv[c].corr(mv[c + "_b"]) for c in v])), 2),
            round(float(np.mean([pl[c].corr(pl[c + "_b"]) for c in v])), 2),
        ]
        for n, v in gr.items()
    }
    # kartki: czy to trwala cecha gracza
    w = x[x.date >= C_.ILE(722)]
    w["pol"] = np.where(w.date >= NOW - pd.Timedelta(days=365), "b", "a")
    h = w.groupby(["player_id", "pol"])[["yellow_cards", "minutes"]].sum().unstack()
    h = h[(h.minutes.min(axis=1) >= 900)]
    kr = float((h.yellow_cards["a"] / h.minutes["a"]).corr(h.yellow_cards["b"] / h.minutes["b"]))
    # kogo klub sciaga
    T = pd.read_parquet(E / "transfers.parquet")
    T["date"] = pd.to_datetime(T.date).dt.tz_localize(None)
    b = pd.read_parquet(E / "born.parquet").born
    T = T[
        (T.date >= C_.TRZY)
        & (T.date <= NOW)
        & T.to_id.isin(now)
        & ~T.loan.fillna(False).astype(bool)
    ].drop_duplicates(["player_id", "to_id", "date"])
    T["age"] = (T.date - T.player_id.map(b)).dt.days / 365.25
    H = {}
    for t, d in T.groupby("to_id"):
        H[int(t)] = dict(
            n=len(d),
            free=int((d.fee_text == "free transfer").sum()),
            paid=int((d.fee > 0).sum()),
            age=round(float(d.age.median()), 1) if d.age.notna().any() else None,
            u23=int((d.age < 23).sum()),
        )
    out = dict(
        nazwy=K,
        styl={int(t): {q: int(rk.at[t, q]) for q in k} for t in rk.index},
        stal=st,
        gracz=keep,
        n_ruch=len(mv),
        n_pl=len(pl),
        kartki=kr,
        n_kartki=len(h),
        zakupy=H,
    )
    json.dump(out, open(E / "app/style.json", "w"), ensure_ascii=False)
    print({k: v for k, v in out.items() if k not in ("styl", "zakupy")})
    print(rk)


if __name__ == "__main__":
    main()
