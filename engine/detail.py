"""Krok 9: szczegoly do filtrow skauta: dokladne pozycje, noga, wzrost, kontrakt, strzaly, stale fragmenty, dostepnosc, trend ceny.
Wynik: data/engine/app/detail.json  {id: {pos:{kod:udzial}, x:{pole:wartosc}, foot, foot_src, height, contract, caps, inj_now}}
"""

from .base import *
from scout.common import norm


# dokladne pozycje z siatki FotMob (rzad, kolumna); b4 = druzyna gra czworka obroncow
def code(p, b4):
    p = int(p)
    r, c = p // 10, p % 10
    if p == 11:
        return "BR"
    if r == 3:
        return {1: "PO", 2: "PO", 8: "LO", 9: "LO"}.get(c, "SO")
    if r == 5:
        return "PW" if c <= 3 else "LW" if c >= 7 else "SO"
    if r in (6, 7) and c in (1, 2, 8, 9):
        return ("PS" if c <= 2 else "LS") if b4 else ("PW" if c <= 2 else "LW")
    if r == 6:
        return "DP"
    if r == 7:
        return "SP"
    if r in (8, 9):
        return "PS" if c <= 3 else "LS" if c >= 7 else "OP"
    if r in (10, 11):
        return "PS" if c <= 3 else "LS" if c >= 7 else "N"


SUM = [
    "goals",
    "assists",
    "xg",
    "xa",
    "xg_non_penalty",
    "total_shots",
    "shots_on_target",
    "big_chances_missed",
    "big_chances_created",
    "chances_created",
    "dribbles_succeeded",
    "dribbles_succeeded_total",
    "offsides",
    "blocks",
    "dispossessed",
    "fouls_committed",
    "was_fouled",
    "yellow_cards",
    "red_cards",
    "dribbled_past",
    "long_balls_completed",
    "line_breaking_passes",
    "passes_completed_total",
    "passes_completed",
    "crosses_completed",
    "crosses_completed_total",
    "corners",
    "penalties_conceded",
    "penalties_won",
    "errors_led_to_shot",
    "error_led_to_goal",
    "headed_clearance",
    "touches",
    "aerial_duels_won",
    "aerial_duels_won_total",
    "ground_duels_won",
    "ground_duels_won_total",
    "acted_as_sweeper",
    "goals_conceded",
    "xgot_faced",
    "saves",
]
P90 = [
    "shots_on_target",
    "big_chances_created",
    "big_chances_missed",
    "offsides",
    "blocks",
    "dispossessed",
    "fouls_committed",
    "dribbled_past",
    "long_balls_completed",
    "line_breaking_passes",
    "ground_duels_won",
    "acted_as_sweeper",
    "touches",
]
from difflib import SequenceMatcher as SM


def tm_match(ids, names, born):
    """gracz FotMob -> wiersz w players.csv: data urodzenia i nazwisko. Samo wspolne imie nie wystarcza"""
    from .m_fee import tm_ids

    t0 = pd.read_csv(
        D / "raw/players.csv.gz",
        usecols=[
            "player_id",
            "name",
            "last_season",
            "date_of_birth",
            "foot",
            "height_in_cm",
            "contract_expiration_date",
            "international_caps",
            "current_club_name",
        ],
    )
    ti = tm_ids(False).set_index("player_id").tm_id
    po = dict(zip(t0.player_id, t0.index))
    R = {int(i): po[ti[i]] for i in ids if i in ti.index and ti[i] in po}
    t = t0[t0.last_season >= 2023].copy()
    t["dob"] = pd.to_datetime(t.date_of_birth, errors="coerce")
    t = t[t.dob.notna()]
    t["k"] = t.name.map(norm)
    ix = {}
    for i, k in zip(t.index, t.k):
        for w in set(k.split()):
            ix.setdefault(w, []).append(i)
    dob = t.dob.to_dict()
    K = t.k.to_dict()
    for i in ids:  # reszta: nazwisko i data urodzenia
        if i in R:
            continue
        n = norm(names[i])
        w = set(n.split())
        d = born.get(i)
        if not w or d is None or d != d:
            continue
        c = []
        for j in {j for x in w if len(x) > 2 for j in ix.get(x, [])}:
            dd = abs((dob[j] - d).days)
            k = set(K[j].split())
            if dd <= 45 and (
                k == w
                or w <= k
                or k <= w
                or dd <= 10
                and K[j][0] == n[0]
                and ((k & w) - {n.split()[0]} or SM(None, n, K[j]).ratio() >= 0.82)
            ):
                c.append((dd - 10 * len(k & w), j))
        if c:
            c.sort()
            if len(c) == 1 or c[1][0] - c[0][0] >= 3:
                R[i] = c[0][1]
    b = t0.loc[sorted(set(R.values()) - set(t.index))].copy()
    b["dob"] = pd.to_datetime(b.date_of_birth, errors="coerce")
    b["k"] = b.name.map(norm)
    return pd.concat([t, b]), R


def main():
    PL_ = json.load(open(E / "app/players.json"))
    ids = [p["id"] for p in PL_]
    I = set(ids)
    BY = {p["id"]: p for p in PL_}
    t0 = NOW - pd.Timedelta(days=365)
    x = pd.read_parquet(
        E / "pm.parquet",
        columns=[
            "match_id",
            "player_id",
            "team_id",
            "date",
            "season",
            "competition_id",
            "minutes",
            "position_id",
            "is_starter",
            "rating",
        ]
        + SUM,
    )
    x = x[x.player_id.isin(I)].sort_values(["date", "match_id"], kind="stable")
    a = x[(x.date >= t0) & (x.date < NOW)].copy()
    full = pd.read_parquet(E / "pm.parquet", columns=["match_id", "team_id", "position_id", "date"])
    full = full[(full.date >= t0) & full.position_id.isin([32, 38])]
    b4 = set(zip(full.match_id, full.team_id))
    s = a[a.position_id > 0].copy()
    s["c"] = [code(p, (m, t) in b4) for p, m, t in zip(s.position_id, s.match_id, s.team_id)]
    s = s[s.c.notna()]
    pm = s.groupby(["player_id", "c"]).minutes.sum().unstack().fillna(0)
    tot = pm.sum(axis=1)
    sh = pm.div(tot, axis=0)
    # pokrycie statystyk rozni sie miedzy ligami: pole liczymy tylko tam, gdzie liga je podaje w min. 80% meczow
    cov = {}
    for c in SUM:
        v = (
            a.groupby(["competition_id", "match_id"])[c]
            .max()
            .notna()
            .groupby("competition_id")
            .mean()
        )
        r = v.max()
        cov[c] = (
            set(v.index[v >= max(0.5 * r, 0.02)])
            if c
            in (
                "penalties_conceded",
                "penalties_won",
                "red_cards",
                "error_led_to_goal",
                "errors_led_to_shot",
                "acted_as_sweeper",
            )
            else set(v.index[v >= 0.8])
        )
    print({c: len(v) for c, v in cov.items()})
    g = a.groupby("player_id")
    S = g[SUM].sum()
    mn = g.minutes.sum()
    lig = g.competition_id.last()
    ok = lambda c: lig.map(lambda l: l in cov[c])
    X = pd.DataFrame(index=S.index)
    n90 = mn / 90
    for c in P90:
        X[c] = (S[c] / n90).where(ok(c) & (mn >= 270))
    X["g12"] = S.goals
    X["a12"] = S.assists
    X["ga12"] = S.goals + S.assists
    X["xg12"] = S.xg.where(ok("xg"))
    X["cards90"] = (S.yellow_cards / n90).where(mn >= 450)
    X["reds"] = S.red_cards
    X["corners90"] = (S.corners / n90).where(mn >= 270)
    X["pens_won"] = S.penalties_won.where(ok("penalties_won"))
    X["err"] = (S.errors_led_to_shot.fillna(0) + S.error_led_to_goal.fillna(0)).where(mn >= 450)
    X["starts"] = g.is_starter.sum()
    X["startp"] = (X.starts / g.size()).where(g.size() >= 5)
    X["mpa"] = mn / g.size()
    X["crossp"] = S.crosses_completed / S.crosses_completed_total.where(
        S.crosses_completed_total >= 15
    )
    X["groundp"] = S.ground_duels_won / S.ground_duels_won_total.where(
        S.ground_duels_won_total >= 25
    )
    X["passv"] = (S.passes_completed_total / n90).where(mn >= 270)
    X["keep"] = (S.touches / S.dispossessed.where(S.dispossessed > 0)).where(
        ok("dispossessed") & (mn >= 450)
    )
    X["ga90"] = ((S.goals + S.assists) / n90).where(mn >= 450)
    X["mpg"] = mn / S.goals.where(S.goals >= 3)
    # biezacy sezon: jesien-wiosna albo wiosna-jesien
    c = x[x.season.isin(C_.TERAZ)].groupby("player_id")[["goals", "assists", "minutes", "xg"]].sum()
    X["gs"] = c.goals.reindex(X.index)
    X["as"] = c.assists.reindex(X.index)
    X["gas"] = X.gs + X["as"]
    X["ms"] = c.minutes.reindex(X.index)
    # ostatnie 5 meczow druzyny: ile minut i goli
    l = a.sort_values("date").groupby("player_id").tail(5).groupby("player_id")
    X["g5"] = l.goals.sum()
    X["a5"] = l.assists.sum()
    X["r5"] = l.rating.mean()
    X["last"] = (NOW - g.date.max()).dt.days
    # strzaly: noga, glowa, dystans, jakosc, skutecznosc wobec xG
    z = pd.read_parquet(
        E / "shots.parquet",
        columns=["match_id", "player_id", "x", "y", "xg", "result", "shot_type", "situation"],
    )
    z = z[z.player_id.isin(I) & (z.result != "OwnGoal")]
    f = (
        z[z.shot_type.isin(["LeftFoot", "RightFoot"]) & (z.situation != "Penalty")]
        .groupby("player_id")
        .shot_type.agg(n="size", l=lambda v: (v == "LeftFoot").mean())
    )
    z = z.merge(a[["match_id", "player_id"]].drop_duplicates(), on=["match_id", "player_id"])
    op = z[z.situation != "Penalty"]
    gg = op.groupby("player_id")
    n = gg.size()
    goal = op.result == "Goal"
    d = np.hypot(105 - op.x, 34 - op.y)
    X["hg"] = (goal & (op.shot_type == "Header")).groupby(op.player_id).sum()
    X["lg"] = (goal & (op.shot_type == "LeftFoot")).groupby(op.player_id).sum()
    X["rg"] = (goal & (op.shot_type == "RightFoot")).groupby(op.player_id).sum()
    X["fkg"] = (goal & (op.situation == "FreeKick")).groupby(op.player_id).sum()
    X["fks"] = (op.situation == "FreeKick").groupby(op.player_id).sum()
    X["outg"] = (goal & (d > 18)).groupby(op.player_id).sum()
    X["pk"] = ((z.situation == "Penalty") & (z.result == "Goal")).groupby(z.player_id).sum()
    X["pka"] = (z.situation == "Penalty").groupby(z.player_id).sum()
    X["dist"] = d.groupby(op.player_id).mean().where(n >= 10)
    xs = op.xg.groupby(op.player_id).sum()
    X["xgs"] = (xs / n).where(n >= 10)
    X["over"] = (goal.groupby(op.player_id).sum() - xs).where(
        (n >= 10) & (op.xg.notna().groupby(op.player_id).mean() > 0.8)
    )
    X["conv"] = (goal.groupby(op.player_id).sum() / n).where(n >= 15)
    shc = set(
        z.merge(
            a[["match_id", "player_id", "competition_id"]], on=["match_id", "player_id"]
        ).competition_id
    )
    hs = lig.map(lambda q: q in shc)
    for k in ("hg", "lg", "rg", "fkg", "fks", "outg", "pk", "pka"):
        X[k] = X[k].fillna(0).where(hs)
    # strzelec bez karnych; gole przy zmianach
    X["npg"] = (S.goals - X.pk).where(hs)
    X["subg"] = a[~a.is_starter.astype(bool)].groupby("player_id").goals.sum()
    X["subg"] = X.subg.fillna(0)
    # trend ceny i urazy
    V = pd.read_parquet(
        E / "squad_match.parquet",
        columns=["match_id", "player_id", "mv", "role", "unav", "unav_ret"],
    )
    V = (
        V[V.player_id.isin(I)]
        .merge(
            pd.read_parquet(E / "matches.parquet", columns=["match_id", "date"]).assign(
                date=lambda q: pd.to_datetime(q.date)
            ),
            on="match_id",
        )
        .sort_values("date")
    )
    v = V[V.mv > 0]
    lastv = v.groupby("player_id").mv.last()
    for k, dd in (("mv12", 365), ("mv6", 182)):
        o = (
            v[
                (v.date <= NOW - pd.Timedelta(days=dd))
                & (v.date >= NOW - pd.Timedelta(days=dd + 120))
            ]
            .groupby("player_id")
            .mv.last()
        )
        X[k] = lastv / o - 1
    X["peak"] = lastv / v.groupby("player_id").mv.max()
    u = V[(V.role == "unavailable") & V.unav.astype(str).str.contains("njur")]
    X["injm"] = u[u.date >= t0].groupby("player_id").size()
    from .export import injury_cover

    ic = injury_cover(
        pd.read_parquet(
            E / "matches.parquet", columns=["match_id", "date", "competition_id"]
        ).assign(date=lambda q: pd.to_datetime(q.date))
    )
    EX = {int(k): v for k, v in json.load(open(E / "app/extras.json")).items()}
    tm_ = pd.Series({i: v["inj"]["g12"] for i, v in EX.items() if "inj" in v}, dtype=float).reindex(
        X.index
    )
    # zgloszenia przed meczem tam, gdzie liga je podaje; historia z Transfermarkt uzupelnia reszte
    X["injm"] = np.fmax(X.injm.fillna(0).where(lig.map(lambda l: ic.get(l, 0) >= 0.2)), tm_)
    X["injd"] = pd.Series(
        {i: v["inj"]["d12"] for i, v in EX.items() if "inj" in v}, dtype=float
    ).reindex(X.index)
    for k, c in (("cupm", "m"), ("cupg", "g")):
        X[k] = (
            pd.Series({i: v["cup"][c] for i, v in EX.items() if "cup" in v}, dtype=float)
            .reindex(X.index)
            .fillna(0)
        )
    cur = V.drop_duplicates("player_id", keep="last")
    cur = cur[(cur.role == "unavailable") & (cur.date >= NOW - pd.Timedelta(days=35))].set_index(
        "player_id"
    )
    # rozwoj: ocena oczyszczona z kontekstu, ostatnie 12 mies. wobec poprzednich 12
    r = pd.read_parquet(E / "rated.parquet", columns=["player_id", "date", "z", "w", "edge"])
    r = r[r.player_id.isin(I)]
    wm = lambda q: (q.z * q.w).groupby(q.player_id).sum() / q.w.groupby(q.player_id).sum().where(
        lambda k: k >= 8
    )
    r1, r0 = wm(r[r.date >= t0]), wm(r[(r.date < t0) & (r.date >= t0 - pd.Timedelta(days=365))])
    X["prog"] = r1 - r0
    rk = lambda q: q.groupby(X.index.map(lambda i: BY[i]["lig"])).rank(pct=True) * 100
    for c in ("prog",):
        X[c] = rk(X[c])
    X["cons"] = r[(r.date >= t0) & (r.w > 0.3)].groupby("player_id").z.std().where(g.size() >= 12)
    X["cons"] = 100 - rk(X.cons)
    # dane fizyczne: oficjalne, tylko Ekstraklasa 2025/26; gracz z dwoma klubami = srednia wazona minutami
    f_ = (
        pd.read_parquet(P / "ekstraklasa_physical.parquet")
        if (P / "ekstraklasa_physical.parquet").is_file()
        else pd.DataFrame(
            columns=[
                "fotmob_player_id",
                "mins_played",
                "distance_m_per90",
                "sprints_per90",
                "top_speed",
            ]
        )
    )
    f_ = f_[
        f_.fotmob_player_id.notna()
        & (f_.mins_played >= 450)
        & f_.distance_m_per90.between(8000, 13500)
        & f_.top_speed.between(26, 37.5)
    ].copy()
    f_["i"] = f_.fotmob_player_id.astype(int)
    gf = f_.groupby("i")
    X["speed"] = gf.top_speed.max()
    X["spr"] = (
        gf.apply(lambda q: np.average(q.sprints_per90, weights=q.mins_played))
        if len(f_)
        else np.nan
    )
    X["km"] = (
        gf.apply(lambda q: np.average(q.distance_m_per90, weights=q.mins_played) / 1000)
        if len(f_)
        else np.nan
    )
    # noga, wzrost, kontrakt: kadra Ekstraklasy, potem swiezy profil, potem zbior Transfermarkt, noga awaryjnie ze strzalow
    FP = (
        pd.concat(
            [
                pd.read_parquet(
                    P / f"{n}.parquet", columns=["player_id", "height_cm", "foot", "contract_end"]
                )
                for n in ("topleagues_player_profiles", "players")
                if (P / f"{n}.parquet").is_file()
            ]
        )
        .drop_duplicates("player_id", keep="last")
        .set_index("player_id")[["height_cm", "foot", "contract_end"]]
        .to_dict("index")
    )
    born = pd.read_parquet(E / "born.parquet").born.to_dict()
    T, R = tm_match(ids, {i: BY[i]["name"] for i in ids}, born)
    T = T.to_dict("index")
    first = x.groupby(["player_id", "team_id"]).date.min()
    now = a.sort_values("date").groupby("player_id").team_id.last()
    since = pd.Series({i: first.get((i, t)) for i, t in now.items()})
    out = {}
    from collections import Counter

    src = Counter()
    for i in ids:
        p = BY[i]
        q = T.get(R.get(i)) or {}
        fp = FP.get(i) or {}
        foot = p["foot"]
        fs = "kadra" if foot else None
        good = lambda v: v is not None and v == v
        if not foot and good(fp.get("foot")):
            foot, fs = fp["foot"], "profil"
        if not foot and good(q.get("foot")):
            foot, fs = q["foot"], "tm"
        if not foot and i in f.index and f.n[i] >= 8:
            l_ = f.l[i]
            foot = (
                "left"
                if l_ >= 0.7
                else "right" if l_ <= 0.3 else ("both" if f.n[i] >= 20 else None)
            )
            fs = "strzaly" if foot else None
        h = (
            p["height"]
            or (
                float(fp["height_cm"])
                if good(fp.get("height_cm")) and 150 < fp["height_cm"] < 215
                else None
            )
            or (
                float(q["height_in_cm"])
                if good(q.get("height_in_cm")) and 150 < q["height_in_cm"] < 215
                else None
            )
        )
        con = p["contract"] or (
            str(fp["contract_end"])[:10]
            if good(fp.get("contract_end")) and str(fp["contract_end"])[:10] >= str(NOW)[:8] + "01"
            else None
        )
        tk, pk = norm(str(q.get("current_club_name") or "")), norm(p["club"] or "")
        moved = (
            not (len(tk) > 4 and len(pk) > 4 and (tk in pk or pk in tk))
            and since.get(i) is not None
            and since.get(i) == since.get(i)
            and since[i] >= C_.S0 - pd.Timedelta(days=16)
        )
        if (
            not con
            and good(q.get("contract_expiration_date"))
            and not moved
            and str(q["contract_expiration_date"])[:10] >= str(NOW)[:8] + "01"
        ):
            con = str(q["contract_expiration_date"])[:10]
        src.update(
            [f"noga:{fs}", "wzrost" if h else "bez wzrostu", "kontrakt" if con else "bez kontraktu"]
        )
        o = dict(
            foot=foot,
            fs=fs,
            height=h,
            contract=con,
            caps=int(q["international_caps"]) if good(q.get("international_caps")) else None,
        )
        if i in sh.index and tot[i] >= 180:
            o["pos"] = {k: round(float(v), 2) for k, v in sh.loc[i].items() if v >= 0.05}
        if i in cur.index:
            o["now"] = [
                cur.unav[i] if isinstance(cur.unav[i], str) else "injury",
                cur.unav_ret[i] if cur.unav_ret[i] not in ("None", "nan") else None,
            ]
        if i in X.index:
            o["x"] = {
                k: round(float(v), 3) for k, v in X.loc[i].items() if v == v and np.isfinite(v)
            }
        out[i] = o
    json.dump(out, open(E / "app/detail.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print(len(out), dict(src))
    print("pokrycie", {k: int(X[k].notna().sum()) for k in X})


if __name__ == "__main__":
    main()
