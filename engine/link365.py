"""Krok 1b: Wegry (NB I). Statystyki z 365Scores przepisane na identyfikatory i kolumny FotMob, zeby liga przeszla przez ten sam silnik.
Mecz laczymy po dacie i skladach, gracza po nazwisku w tym samym meczu i druzynie. Wynik: data/engine/extra_pm.parquet
"""

from .base import *
from scout.common import norm

HU = 212
MAP = {
    "goals": "goals",
    "assists": "assists",
    "total_shots": "total_shots",
    "shots_on_target": "shots_on_target",
    "shots_off_target": "shots_off_target",
    "key_passes": "chances_created",
    "passes_completed": "passes_completed",
    "passes_completed_total": "passes_completed_total",
    "long_passes_completed": "long_balls_completed",
    "long_passes_completed_total": "long_balls_completed_total",
    "crosses_completed": "crosses_completed",
    "crosses_completed_total": "crosses_completed_total",
    "touches": "touches",
    "ground_duels_won": "ground_duels_won",
    "ground_duels_won_total": "ground_duels_won_total",
    "aerial_duels_won": "aerial_duels_won",
    "aerial_duels_won_total": "aerial_duels_won_total",
    "dribbles_succeeded": "dribbles_succeeded",
    "dribbles_succeeded_total": "dribbles_succeeded_total",
    "tackles_won_total": "tackles",
    "interceptions": "interceptions",
    "recoveries": "recoveries",
    "clearances": "clearances",
    "blocks": "blocks",
    "big_chances_created": "big_chances_created",
    "big_chances_missed": "big_chances_missed",
    "fouls_committed": "fouls_committed",
    "was_fouled": "was_fouled",
    "offsides": "offsides",
    "saves": "saves",
    "goals_conceded": "goals_conceded",
    "dribbled_past": "dribbled_past",
    "yellow_cards": "yellow_cards",
    "red_cards": "red_cards",
}


def words(s):
    return frozenset(norm(str(s)).split())


def main():
    if not (P / "365_player_match.parquet").is_file():
        print("bez danych 365Scores")
        return
    a = pd.read_parquet(P / "365_player_match.parquet")
    A = pd.read_parquet(P / "365_matches.parquet")
    a = a[a.competition_id == 137].copy()
    A = A[A.competition_id == 137]
    M = pd.read_parquet(E / "matches.parquet")
    M = M[M.competition_id == HU].copy()
    M["d"] = pd.to_datetime(M.date)
    L = pd.read_parquet(P / "lineups.parquet")
    L = L[L.match_id.isin(M.match_id)].copy()
    a["k"] = a.name.map(words)
    L["k"] = L.player_name.map(words)
    LL = {k: g for k, g in L.groupby(["match_id", "is_home"])}
    W = {k: frozenset().union(*g.k) for k, g in LL.items()}
    V = {k: frozenset().union(*g.k) for k, g in a.groupby(["match_id", "is_home"])}
    mm = {}
    for r in A.itertuples():
        c = M[(M.d - pd.Timestamp(r.date)).abs() <= pd.Timedelta(days=1)]
        s = sorted(
            (
                (sum(len(V[r.match_id, z] & W.get((m, z), frozenset())) for z in (True, False)), m)
                for m in c.match_id
            ),
            reverse=True,
        )
        if s and s[0][0] >= 20 and (len(s) == 1 or s[0][0] >= 2 * s[1][0]):
            mm[r.match_id] = s[0][1]
    # gracz: wspolne slowa nazwiska + numer; przypisanie 1:1 w druzynie, potem glosowanie po wszystkich meczach
    from scipy.optimize import linear_sum_assignment as lsa

    votes = {}
    for (g, h), x in a.groupby(["match_id", "is_home"]):
        q = LL.get((mm.get(g), h))
        if q is None:
            continue
        S = np.array(
            [
                [len(u & v) * 2 + (n == m) * 1.0 for v, m in zip(q.k, q.shirt_number)]
                for u, n in zip(x.k, x.shirt_number)
            ]
        )
        i, j = lsa(-S)
        for u, v in zip(i, j):
            if S[u, v] >= 1:
                votes[x.player_id.iloc[u], int(q.player_id.iloc[v])] = (
                    votes.get((x.player_id.iloc[u], int(q.player_id.iloc[v])), 0) + S[u, v]
                )
    T = pd.DataFrame(
        [(p, f, v) for (p, f), v in votes.items()], columns=["p", "f", "v"]
    ).sort_values("v", ascending=False)
    T["share"] = T.v / T.groupby("p").v.transform("sum")
    T = T[(T.share >= 0.6)].drop_duplicates("p").drop_duplicates("f")
    ID = dict(zip(T.p, T.f))
    a["match_id"] = a.match_id.map(mm)
    a["pid"] = a.player_id.map(ID)
    n = len(a)
    miss = a[a.pid.isna()]
    a = a.dropna(subset=["match_id", "pid"])
    o = pd.DataFrame({"match_id": a.match_id.astype("int64"), "player_id": a.pid.astype("int64")})
    m = M.set_index("match_id")
    o["team_id"] = np.where(a.is_home, o.match_id.map(m.home_id), o.match_id.map(m.away_id))
    o["name"] = a.name
    o["minutes"] = a.minutes
    o["rating"] = a.rating.astype(float)
    o["is_home"] = a.is_home
    o["is_starter"] = a.is_starter
    pos = (
        L.drop_duplicates(["match_id", "player_id"])
        .set_index(["match_id", "player_id"])
        .position_id
    )
    o["position_id"] = [pos.get(k, np.nan) for k in zip(o.match_id, o.player_id)]
    o["is_goalkeeper"] = (o.position_id == 11) | (a.position == "Goalkeeper")
    o["competition_id"] = HU
    o["season"] = o.match_id.map(m.season)
    for s, d in MAP.items():
        o[d] = a[s].astype(float)
    cnt = [d for d in MAP.values() if d not in ("saves", "goals_conceded")]
    full = o.passes_completed.notna()
    o.loc[full, cnt] = o.loc[full, cnt].fillna(
        0
    )  # brak pozycji na liscie zdarzen gracza ze statystykami = zero; bez statystyk zostaje null
    gk = o.is_goalkeeper & full
    o.loc[gk, ["saves", "goals_conceded"]] = o.loc[gk, ["saves", "goals_conceded"]].fillna(0)
    o["duels_won"] = o.ground_duels_won + o.aerial_duels_won
    o["duels_lost"] = (o.ground_duels_won_total - o.ground_duels_won) + (
        o.aerial_duels_won_total - o.aerial_duels_won
    )
    # inna skala ocen: srednia i rozrzut w kazdej formacji dopasowane do lig FotMob o podobnej sile
    r = pd.read_parquet(
        E / "player_match.parquet",
        columns=["competition_id", "season", "position_id", "rating", "minutes"],
    )
    r = r[
        r.competition_id.isin([122, 189, 182, 252])
        & r.season.isin([C_.SEZ1, C_.SEZ])
        & (r.minutes >= 15)
        & r.rating.notna()
    ]
    grp = lambda p: p.map(slot).fillna("zm")
    r["g"] = grp(r.position_id)
    t = r.groupby("g").rating.agg(["mean", "std"])
    g = grp(o.position_id)
    u = o[o.minutes >= 15].groupby(g).rating.agg(["mean", "std"])
    raw = o.rating.copy()
    o["rating"] = (
        ((o.rating - g.map(u["mean"])) / g.map(u["std"]) * g.map(t["std"]) + g.map(t["mean"]))
        .clip(3, 10)
        .round(2)
    )
    o.reset_index(drop=True).to_parquet(E / "extra_pm.parquet")
    R = dict(
        mecze=len(mm),
        z_meczow=len(A),
        wiersze=len(o),
        z_wierszy=n,
        graczy=int(o.player_id.nunique()),
        bez_pary=int(miss.player_id.nunique()),
        minuty_bez_pary=float(miss.minutes.sum() / (miss.minutes.sum() + o.minutes.sum())),
        skala_przed=[round(float(raw.mean()), 2), round(float(raw.std()), 2)],
        skala_po=[round(float(o.rating.mean()), 2), round(float(o.rating.std()), 2)],
    )
    json.dump(R, open(E / "link365_report.json", "w"))
    print(R)
    print(miss.groupby("name").minutes.sum().sort_values(ascending=False).head(8).to_dict())


if __name__ == "__main__":
    main()
