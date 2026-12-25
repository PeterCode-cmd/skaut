"""Krok 11: widok "Za granica": kto odszedl z Ekstraklasy i co robi dzis oraz Polacy w ligach zagranicznych.
Wynik: data/engine/app/abroad.json"""

from .base import *

n_ = lambda v, d=2: None if v is None or v != v else round(float(v), d)


def main():
    PL_ = json.load(open(E / "app/players.json"))
    BY = {p["id"]: p for p in PL_}
    now = {p["id"] for p in PL_ if p["ek"]}
    old = json.load(open(E / "app/leagues.json"))
    L = {int(k): v["L"] for k, v in old.items()}
    M = pd.read_parquet(
        E / "matches.parquet",
        columns=["match_id", "date", "competition_id", "home_id", "home", "away_id", "away"],
    )
    M["date"] = pd.to_datetime(M.date)
    u = pd.concat(
        [
            M[["date", "home_id", "home", "competition_id"]].set_axis(["d", "t", "n", "c"], axis=1),
            M[["date", "away_id", "away", "competition_id"]].set_axis(["d", "t", "n", "c"], axis=1),
        ]
    ).sort_values("d")
    TN = dict(zip(u.t, u.n))
    r = u[u.d >= str(C_.S0.date())]
    TL = dict(zip(r.t, r.c))
    x = pd.read_parquet(
        E / "pm.parquet",
        columns=[
            "match_id",
            "player_id",
            "name",
            "team_id",
            "competition_id",
            "date",
            "minutes",
            "goals",
            "assists",
            "pg",
            "season",
        ],
    )
    x["date"] = pd.to_datetime(x.date)
    x = x.sort_values(["date", "match_id"], kind="stable")
    pr = pd.read_parquet(E / "profiles.parquet").drop_duplicates("player_id").set_index("player_id")
    V = pd.read_parquet(E / "values.parquet", columns=["player_id", "date", "value"])
    V["date"] = pd.to_datetime(V.date)
    V = V[V.value > 0].sort_values("date")
    VG = {k: (g.date.values, g.value.values) for k, g in V.groupby("player_id")}
    T = pd.read_parquet(E / "transfers.parquet")
    T["date"] = pd.to_datetime(T.date).dt.tz_localize(None)
    T = T[T.date <= NOW].sort_values("date", kind="stable")
    TG = {k: g for k, g in T.groupby("player_id")}
    sm = (
        pd.read_parquet(
            E / "squad_match.parquet",
            columns=["match_id", "player_id", "name", "team_id", "team", "country"],
        )
        .merge(M[["match_id", "date", "competition_id"]], on="match_id")
        .sort_values("date")
        .drop_duplicates("player_id", keep="last")
        .set_index("player_id")
    )
    cur = pd.read_pickle(E / "cur.pkl").drop_duplicates("player_id").set_index("player_id")
    born = pd.read_parquet(E / "born.parquet").born
    ekc = set(M[(M.competition_id == PL)].home_id)

    def val(i, d=None, tol=130):
        g = VG.get(i)
        if g is None:
            return None
        if d is None:
            return float(g[1][-1]) if g[0][-1] >= np.datetime64(C_.S0) else None
        k = np.abs(g[0] - np.datetime64(d))
        j = int(k.argmin())
        return float(g[1][j]) if k[j] <= np.timedelta64(tol, "D") else None

    def today(i):
        """gdzie jest dzis: klub, liga i ile gra w ostatnich 4 miesiacach"""
        p = BY.get(i)
        c = cur.loc[i] if i in cur.index else None
        q = pr.loc[i] if i in pr.index else None
        s = sm.loc[i] if i in sm.index else None
        if p is not None:
            t, cl = p["team"], p["club"]
        elif (
            q is not None
            and isinstance(q.team, str)
            and q.team
            and not (s is not None and s.date >= NOW - pd.Timedelta(days=60))
        ):
            t, cl = (int(q.team_id) if q.team_id == q.team_id and q.team_id else None), q.team
        elif s is not None:
            t, cl = int(s.team_id), s.team
        else:
            t, cl = None, None
        lg = TL.get(t) if t else None
        if (
            lg is None
            and s is not None
            and s.date >= NOW - pd.Timedelta(days=60)
            and s.team_id == t
        ):
            lg = int(s.competition_id)
        mine = c is not None and c.team_id == t
        d = born.get(i)
        co = (
            q.contract
            if q is not None and isinstance(q.contract, str) and q.contract >= str(NOW)[:8] + "01"
            else None
        )
        return dict(
            id=int(i),
            name=(
                p["name"]
                if p
                else (
                    s["name"]
                    if s is not None and isinstance(s["name"], str)
                    else q["name"] if q is not None else str(i)
                )
            ),
            age=n_((NOW - d).days / 365.25, 1) if d is not None and d == d else None,
            g=c.pg if c is not None else None,
            nat=s.country if s is not None and isinstance(s.country, str) else None,
            team=t,
            club=cl,
            lig=int(lg) if lg is not None and lg in LEAGUE else None,
            L=n_(L.get(lg)) if lg is not None else None,
            mins=int(c.mins) if c is not None else 0,
            share=n_(c.share120) if mine else None,
            value=(p or {}).get("value") or val(i),
            own=(p or {}).get("own"),
            form=(p or {}).get("form"),
            mk=(p or {}).get("mk"),
            contract=co,
            loan=(p or {}).get("loan"),
            panel=i in BY,
        )

    # I liga: minuty z 90minut, gracz rozpoznany przez id_map
    q = moze(P / "iliga_player_match.parquet", "match_id player_id team_name date minutes")
    q["date"] = pd.to_datetime(q.date)
    q = q[q.date >= NOW - pd.Timedelta(days=150)]
    tn = q.groupby("team_name").match_id.nunique()
    k = q.groupby("player_id").agg(m=("minutes", "sum"), t=("team_name", "last"))
    im = pd.read_parquet(P / "id_map.parquet")
    im = im[im.id90.notna()]
    I1 = {
        int(a): n_(min(k.m[int(b)] / (tn[k.t[int(b)]] * 90), 1))
        for a, b in zip(im.player_id, im.id90)
        if int(b) in k.index
    }
    # --- byli w Ekstraklasie: min. 270 minut od sezonu 2022/23, dzis w innym klubie
    e = x[x.competition_id == PL]
    g = e.groupby("player_id").agg(
        m=("minutes", "sum"),
        gl=("goals", "sum"),
        a=("assists", "sum"),
        last=("date", "max"),
        t=("team_id", "last"),
        pg=("pg", "last"),
    )
    g = g[(g.m >= 270) & ~g.index.isin(now)]
    ex = []
    for i, r in g.iterrows():
        o = today(i)
        tr = TG.get(i)
        fee = None
        typ = None
        left = r["last"]
        to = None
        if tr is not None:
            k = tr[
                (tr.date >= r["last"] - pd.Timedelta(days=20)) & (tr.from_id == r.t)
                | (tr.date >= r["last"]) & ~tr.to_id.isin([r.t])
            ]
            if len(k):
                k = k.iloc[0]
                left = k.date
                fee = n_(k.fee, 0) if k.fee == k.fee else None
                typ = k.fee_text if isinstance(k.fee_text, str) else None
                to = k.to_club
        after = (
            x[(x.player_id == i) & (x.date > r["last"]) & (x.competition_id != PL)]
            if i in cur.index or i in BY
            else x.iloc[:0]
        )
        v0 = val(i, r["last"])
        v1 = o["value"]
        free = (o["club"] or "").lower() in ("", "free agent", "without club") or (
            i in pr.index and pr.status[i] in ("unattached", "retired")
        )
        if o["lig"] == 197 and i in I1:
            o["share"] = I1[i]
        st = (
            "wolny"
            if free
            else (
                "poza"
                if o["lig"] is None or o["lig"] == 136 or (o["lig"] == 197 and i not in I1)
                else "gra" if (o["share"] or 0) >= 0.5 else "malo"
            )
        )
        if o["lig"] == PL or o["team"] in ekc and TL.get(o["team"]) == PL:
            continue  # wrocil albo nadal nalezy do klubu Ekstraklasy
        ex.append(
            {
                **o,
                "g": o["g"] or r.pg,
                "from_": TN.get(r.t),
                "from_id": int(r.t),
                "ekm": int(r.m),
                "ekg": int(r.gl),
                "eka": int(r.a),
                "left": str(left)[:10],
                "fee": fee,
                "how": typ,
                "to": to,
                "v0": v0,
                "ch": n_(v1 / v0 - 1) if v0 and v1 else None,
                "st": st,
                "after": int(after.minutes.sum()),
            }
        )
    # --- Polacy za granica: kazdy, kto byl jesienia w kadrze meczowej albo jest w panelu
    s = sm[(sm.country == "Poland") & (sm.date >= C_.S0) & ~sm.competition_id.isin([PL, 197])]
    ids = (set(s.index) | {p["id"] for p in PL_ if p["nat"] == "Poland" and not p["ek"]}) - now
    pol = []
    ekm = e.groupby("player_id").minutes.sum()
    for i in ids:
        o = today(int(i))
        if o["lig"] in (PL, 197) or o["club"] is None:
            continue
        if o["g"] is None:
            q = x[x.player_id == i].pg
            o["g"] = q.iloc[-1] if len(q) else None
        o["st"] = (
            "poza"
            if o["lig"] is None or o["lig"] == 136
            else "gra" if (o["share"] or 0) >= 0.5 else "malo"
        )
        o["ekm"] = int(ekm.get(i, 0))
        pol.append(o)
    json.dump(
        dict(ex=ex, pl=pol),
        open(E / "app/abroad.json", "w"),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    d = pd.DataFrame(ex)
    print(
        "byli w Ekstraklasie",
        len(ex),
        d.st.value_counts().to_dict(),
        "z wartoscia przy odejsciu i dzis",
        d.ch.notna().sum(),
        "mediana zmiany",
        d.ch.median(),
        "w panelu",
        d.panel.sum(),
    )
    print(
        d.sort_values("value", ascending=False)[
            ["name", "from_", "left", "club", "lig", "v0", "value", "ch", "share", "st", "fee"]
        ]
        .head(14)
        .to_string()
    )
    q = pd.DataFrame(pol)
    print("Polacy", len(pol), q.st.value_counts().to_dict(), "w panelu", q.panel.sum())
    print(q[~q.panel][["name", "club", "lig", "mins", "value", "st"]].head(25).to_string())


if __name__ == "__main__":
    main()
