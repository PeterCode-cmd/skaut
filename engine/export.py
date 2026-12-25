"""Krok 8: pliki dla panelu: gracze (Ekstraklasa + rynek), role, podobne przypadki, kluby."""

from .base import *
import pickle, re

ROLES = {
    "GK": {
        "Grający nogami": dict(pass_acc=1, longp=1, touches=0.7),
        "Dominujący przedpole": dict(high_claims=1.4, recoveries=0.6),
    },
    "CB": {
        "Wyprowadzający piłkę": dict(
            passes_completed=1, passes_into_final_third=1, longp=0.7, pass_acc=0.5
        ),
        "Od pojedynków": dict(aer=1, aerial_duels_won=0.9, duel=0.8, clearances=0.7),
        "Doskakujący": dict(tackles=1, interceptions=1.1, recoveries=0.9),
    },
    "FB": {
        "Ofensywny": dict(
            xa=1,
            chances_created=1,
            crosses_completed=0.8,
            touches_in_opposition_box=0.8,
            dribbles_succeeded=0.5,
        ),
        "Defensywny": dict(tackles=1, interceptions=0.9, duel=0.9, clearances=0.6),
        "Rozgrywający": dict(passes_into_final_third=1.1, passes_completed=1, pass_acc=0.7),
    },
    "CM": {
        "Odbierający": dict(tackles=1, interceptions=1, recoveries=0.9, duel=0.7),
        "Rozgrywający": dict(
            passes_completed=1, passes_into_final_third=1, longp=0.6, pass_acc=0.6
        ),
        "Ofensywny": dict(
            xg_non_penalty=0.9,
            xa=0.9,
            chances_created=1,
            total_shots=0.7,
            touches_in_opposition_box=0.7,
        ),
    },
    "AM": {
        "Drybler": dict(
            dribbles_succeeded=1.3, drib=0.5, was_fouled=0.8, touches_in_opposition_box=0.4
        ),
        "Kreator": dict(
            chances_created=1.1, xa=1.1, passes_into_final_third=0.7, crosses_completed=0.5
        ),
        "Strzelec": dict(
            goals=0.7, xg_non_penalty=1.2, total_shots=1, touches_in_opposition_box=0.7
        ),
    },
    "ST": {
        "Egzekutor": dict(
            xg_non_penalty=1.2, goals=0.8, touches_in_opposition_box=0.8, total_shots=0.7
        ),
        "Wieża": dict(aerial_duels_won=1.2, aer=0.9, duel=0.6),
        "Łącznik": dict(
            chances_created=1,
            xa=1,
            passes_completed=0.8,
            passes_into_final_third=0.7,
            dribbles_succeeded=0.4,
        ),
    },
}
AR = {
    "F": {
        "Finalizacja": ["xg_non_penalty", "total_shots", "touches_in_opposition_box", "goals"],
        "Kreacja": ["xa", "chances_created", "crosses_completed"],
        "Gra piłką": ["passes_into_final_third", "passes_completed", "pass_acc", "longp"],
        "Drybling": ["dribbles_succeeded", "drib", "was_fouled"],
        "Pojedynki": ["duel", "aer", "aerial_duels_won"],
        "Obrona": ["tackles", "interceptions", "recoveries"],
    },
    "GK": {
        "Gra na przedpolu": ["high_claims", "recoveries"],
        "Gra nogami": ["pass_acc", "longp", "touches"],
    },
}
SHOW = [
    "goals",
    "xg_non_penalty",
    "xa",
    "total_shots",
    "touches_in_opposition_box",
    "chances_created",
    "dribbles_succeeded",
    "passes_into_final_third",
    "passes_completed",
    "crosses_completed",
    "tackles",
    "interceptions",
    "recoveries",
    "clearances",
    "aerial_duels_won",
    "was_fouled",
    "saves",
    "goals_prevented",
    "high_claims",
    "pass_acc",
    "longp",
    "duel",
    "aer",
    "drib",
    "savep",
]


def injury_cover(mt):
    """{liga: udzial druzynomeczow z jakimkolwiek zgloszeniem nieobecnosci w ostatnim roku}"""
    s = pd.read_parquet(E / "squad_match.parquet", columns=["match_id", "team_id", "role"]).merge(
        mt[mt.date >= NOW - pd.Timedelta(days=365)][["match_id", "competition_id"]], on="match_id"
    )
    return (
        s.assign(u=s.role == "unavailable")
        .groupby(["competition_id", "match_id", "team_id"])
        .u.max()
        .groupby("competition_id")
        .mean()
        .to_dict()
    )


def clubs_now(C, mt):
    """obecny klub spoza Ekstraklasy: ostatnia kadra meczowa; swiezy profil tylko, gdy gracz zmienil klub po tym meczu albo dawno nie byl w kadrze.
    Zwraca {id: (id klubu, nazwa, klub ze statystyk gdy inny, klub macierzysty wypozyczonego)}"""
    s = pd.read_parquet(
        E / "squad_match.parquet", columns=["match_id", "player_id", "team_id", "team", "role"]
    ).merge(mt[["match_id", "date"]], on="match_id")
    s = (
        s[s.player_id.isin(C.index)]
        .sort_values("date")
        .drop_duplicates("player_id", keep="last")
        .set_index("player_id")
    )
    pr = pd.read_parquet(E / "profiles.parquet").drop_duplicates("player_id").set_index("player_id")
    T = pd.read_parquet(E / "transfers.parquet")
    T["date"] = pd.to_datetime(T.date).dt.tz_localize(None)
    T = T[T.date <= NOW].sort_values("date", kind="stable")
    TT = dict(zip(zip(T.player_id, T.to_id), zip(T.date, T.from_club, T.loan)))
    o = {}
    for i in C.index:
        if i not in s.index:
            continue
        t, nm, d = s.team_id[i], s.team[i], s.date[i]
        stat = C.team_id[i]
        loan = None
        if i in pr.index and pr.team_id[i] == pr.team_id[i] and pr.team_id[i]:
            q = TT.get((i, pr.team_id[i]))
            if pr.team_id[i] != t and ((q and q[0] >= d) or (NOW - d).days > 60):
                t, nm = pr.team_id[i], pr.team[i]
            if pr.team_id[i] == t and pr.on_loan[i] and q and q[2] and q[1] != nm:
                loan = q[1]
        o[i] = (int(t), nm, None if t == stat else _name(mt, stat), loan)
    return o


_N = {}


def _name(mt, t):
    if not _N:
        l = mt.sort_values("date")
        _N.update({**dict(zip(l.home_id, l.home)), **dict(zip(l.away_id, l.away))})
    return _N.get(t)


def main():
    C = pd.read_pickle(E / "cur.pkl")
    F = pd.read_parquet(E / "snap2.parquet")
    from .kadry import main as kadry

    old = kadry(C)
    mt = pd.read_parquet(E / "matches.parquet")
    mt["date"] = pd.to_datetime(mt.date)
    sq = pd.Series({i: p["team"] for i, p in old.items()})
    ok = (C.mins >= 300) & ~(C.age < 15) & ~(C.age > 42) | C.player_id.isin(
        old
    )  # od 300 minut, wszystkie ligi; poziom i statystyki na mecz dopiero od 450
    # urazy: liga, ktora prawie ich nie zglasza, dostaje 'brak danych' zamiast zera
    INJ = injury_cover(mt)
    # klub: aktualny z ostatniego skladu; kadry Ekstraklasy z engine/kadry.py
    C = C[ok | (C.lig == PL)].copy()
    C = C.set_index("player_id", drop=False)
    last = mt[mt.date >= C_.S0]
    TN = {**dict(zip(last.home_id, last.home)), **dict(zip(last.away_id, last.away))}
    _c = pd.read_csv(D / "raw/clubs.csv.gz", usecols=["club_id", "name"])
    TN.update(
        {
            -float(a): re.sub(
                r" (Football Club|Club de F.tbol|C\.F\.|F\.C\.|S\.A\.D\.|Association).*$", "", b
            )
            for a, b in zip(_c.club_id, _c.name)
        }
    )
    # role i obszary jako percentyle w lidze i na pozycji
    big = C[C.mins >= 450]
    rl = {}
    ar = {}
    for g in G:
        i = C.index[C.pg == g]
        for n, w in ROLES[g].items():
            v = sum(C.loc[i, "p_" + k].fillna(0) * x for k, x in w.items()) / np.sqrt(
                sum(x * x for x in w.values())
            )
            rl[g, n] = v
        for n, k in AR["GK" if g == "GK" else "F"].items():
            ar[g, n] = C.loc[i, ["p_" + z for z in k]].mean(axis=1)

    def pct(v, ref):
        r = np.sort(ref.dropna().values)
        return np.clip(np.searchsorted(r, v.values) / max(len(r), 1) * 100, 1, 99)

    RP = {}
    AP = {}
    SP = {}
    for g in G:
        for L_, d in C[C.pg == g].groupby("lig"):
            ref = d.index[d.mins >= 450]
            if len(ref) < 8:
                continue
            for n in ROLES[g]:
                for a, b in zip(d.index, pct(rl[g, n][d.index], rl[g, n][ref])):
                    RP.setdefault(a, {})[n] = round(float(b))
            for n in AR["GK" if g == "GK" else "F"]:
                if ar[g, n][ref].notna().sum() < 8:
                    continue
                for a, b in zip(d.index, pct(ar[g, n][d.index], ar[g, n][ref])):
                    if ar[g, n][a] == ar[g, n][a]:
                        AP.setdefault(a, {})[n] = round(float(b))
            for k in SHOW:
                if (k in ("saves", "goals_prevented", "high_claims", "savep")) != (
                    g == "GK"
                ) and not (
                    g == "GK"
                    and k in ("pass_acc", "longp", "passes_completed", "recoveries", "aer")
                ):
                    continue
                v = d["p_" + k]
                if v[ref].notna().sum() < 8:
                    continue
                for a, b in zip(d.index, pct(v, v[ref])):
                    if v[a] == v[a] and d.loc[a, "r_" + k] == d.loc[a, "r_" + k]:
                        SP.setdefault(a, {})[k] = [
                            round(float(d.loc[a, "r_" + k]), 3),
                            round(float(b)),
                        ]
    sd = pd.read_parquet(E / "pm.parquet", columns=["player_id", "date", "position_id", "minutes"])
    sd = sd[
        (sd.date >= NOW - pd.Timedelta(days=365)) & (sd.position_id > 0) & (sd.position_id != 11)
    ]
    sd["c"] = sd.position_id % 10
    sd["s"] = np.where(sd.c <= 3, "P", np.where(sd.c >= 7, "L", "S"))
    sd = sd.groupby(["player_id", "s"]).minutes.sum().unstack().fillna(0)
    sh = sd.div(sd.sum(axis=1), axis=0)
    side = np.where(sh.get("L", 0) >= 0.55, "L", np.where(sh.get("P", 0) >= 0.55, "P", "O"))
    SI = dict(zip(sh.index, side))
    # sezony: srednie gole i asysty
    x = pd.read_parquet(
        E / "pm.parquet",
        columns=[
            "player_id",
            "season",
            "competition_id",
            "minutes",
            "goals",
            "assists",
            "xg",
            "xa",
            "rating",
            "match_id",
            "team_id",
        ],
    )
    x = (
        x[x.player_id.isin(C.index)]
        .merge(mt[["match_id", "date"]], on="match_id")
        .sort_values(["date", "match_id"], kind="stable")
    )
    x["y"] = x.season.str[:4].astype(int)
    xa = x.groupby("match_id").xg.max().notna()
    x["hx"] = x.match_id.map(xa)
    s = (
        x.groupby(["player_id", "y", "season", "competition_id"])
        .agg(
            m=("minutes", "sum"),
            ap=("match_id", "size"),
            g=("goals", "sum"),
            a=("assists", "sum"),
            xg=("xg", "sum"),
            xa=("xa", "sum"),
            hx=("hx", "mean"),
            r=("rating", "mean"),
            t=("team_id", "last"),
        )
        .reset_index()
    )
    SE = {}
    for r in s.sort_values("y").itertuples():
        SE.setdefault(r.player_id, []).append(
            [
                r.season,
                LEAGUE[r.competition_id],
                int(r.ap),
                int(r.m),
                int(r.g),
                int(r.a),
                round(r.xg, 1) if r.hx > 0.8 else None,
                round(r.xa, 1) if r.hx > 0.8 else None,
                round(r.r, 2) if r.r == r.r else None,
                TN.get(r.t),
            ]
        )
    ys = s.groupby(["player_id", "y"])[["m", "g", "a"]].sum().reset_index()
    full = ys[(ys.m >= 600)]
    av = full.groupby("player_id").agg(n=("y", "size"), g=("g", "mean"), a=("a", "mean"))
    pr = pd.read_parquet(E / "profiles.parquet").drop_duplicates("player_id").set_index("player_id")
    n = lambda v, d=3: None if v is None or v != v else round(float(v), d)
    out = []
    KL = clubs_now(C, mt)
    for i, r in C.iterrows():
        o = old.get(i)
        pl = i in old
        if r.lig == PL and not pl:
            continue
        t = sq.get(i) if pl else KL[i][0] if i in KL else r.team_id
        k_ = None if pl else KL.get(i)
        q = [n(np.exp(r[f"q{k}"]) - 1) for k in range(5)] if r.get("q2") == r.get("q2") else None
        has = r.mins >= 450
        hg = has and r.pg != "GK"
        mv_ = bool(
            k_ and k_[2]
        )  # bramkarzy z danych nie oceniamy: rok do roku ocena prawie sie nie powtarza; mv_ = juz po transferze
        out.append(
            dict(
                id=int(i),
                name=o["name"] if o else (r.sname if isinstance(r.sname, str) else r["name"]),
                age=n(o["age"] if o else r.age, 1),
                g=r.pg,
                pos=o["position"] if o else None,
                ek=pl,
                lig=int(PL if pl else r.lig),
                team=int(t) if t == t and t is not None else None,
                club=o["club"] if o else k_[1] if k_ else TN.get(r.team_id),
                was=k_[2] if k_ else None,
                loan=k_[3] if k_ else None,
                nat=r.country if isinstance(r.country, str) else (o or {}).get("nat"),
                foot=(o or {}).get("foot"),
                height=(o or {}).get("height"),
                contract=(o or {}).get("contract"),
                value=n(r.value, 0),
                mins=int(r.mins),
                apps=int(r.apps),
                share=n(r.share, 2),
                s120=n(r.share120, 2),
                inj=n(r.injshare, 2) if INJ.get(PL if pl else int(r.lig), 0) >= 0.2 else None,
                lvl=n(r.pct, 0) if hg and r.lig == PL else None,
                mk=n(r.pct_mkt, 0) if hg and r.lig != PL else None,
                mkr=[n(r.mk_lo, 0), n(r.mk_hi, 0)] if hg and r.lig != PL else None,
                lo=n(r.lo, 0) if hg and r.lig == PL else None,
                hi=n(r.hi, 0) if hg and r.lig == PL else None,
                own=n(r.pct_own, 0) if hg else None,
                form=n(r.form_t, 2),
                fair=n(np.exp(r.fair), 0) if has and r.fair == r.fair else None,
                gap=n(np.exp(r.gap) - 1, 2) if has and r.gap == r.gap else None,
                q=q,
                up=n(r.up) if has and not mv_ else None,
                out=n(r.out) if has and not mv_ else None,
                ppl=n(r.ppl) if r.lig != PL and has else None,
                ligpl=bool(r.lig == PL),
                side=SI.get(i),
                roles=RP.get(i),
                areas=AP.get(i),
                st=SP.get(i),
                sg=n(av.g.get(i), 1),
                sa=n(av.a.get(i), 1),
                sn=int(av.n.get(i, 0)),
                why=r.why if isinstance(r.why, list) else None,
                u=(
                    {
                        k: n(r["u_" + k], 2)
                        for k in (
                            "Wiek",
                            "Gra i forma",
                            "Minuty",
                            "Wartość rynkowa",
                            "Drużyna i liga",
                        )
                    }
                    if has and not mv_ and r.up == r.up
                    else None
                ),
            )
        )
    got = {p["id"] for p in out}
    for i, o in old.items():  # kadrowicze bez zadnych minut w ostatnim roku
        if i not in got:
            out.append(
                dict(
                    id=i,
                    name=o["name"],
                    age=o["age"],
                    g=o["grp"],
                    pos=o["position"],
                    ek=True,
                    lig=PL,
                    team=int(sq[i]),
                    club=o["club"],
                    nat=o["nat"],
                    foot=o["foot"],
                    height=o["height"],
                    contract=o["contract"],
                    value=o["value"],
                    was=None,
                    loan=None,
                    mins=0,
                    apps=0,
                    share=0,
                    s120=0,
                    inj=None,
                    lvl=None,
                    lo=None,
                    hi=None,
                    own=None,
                    form=None,
                    fair=None,
                    gap=None,
                    q=None,
                    up=None,
                    out=None,
                    ppl=None,
                    ligpl=False,
                    mk=None,
                    mkr=None,
                    side=None,
                    roles=None,
                    areas=None,
                    st=None,
                    sg=None,
                    sa=None,
                    sn=0,
                    why=None,
                    u=None,
                )
            )
    # podobne przypadki z PEWNYM wynikiem: 28 lig, stan sprzed roku lub dawniej
    H = F[(F.t <= C_.PELNE) & (F.mins >= 600) & F.L.between(-0.65, 0.5) & F.mv.notna()].copy()
    from .m_market import add_level
    from .m_minutes import AG

    F2 = F.copy()
    F2["lvl"], _ = add_level(F2, NOW + pd.Timedelta(days=370))
    H["lvl"] = F2.lvl.reindex(H.index)
    H["ch"] = np.log(H.y_mv / H.mv)
    H["mvd"] = (H.s_L - H.L >= 0.15) & (H.s_team != H.team_id)
    CS = {}
    for g in G:
        h = H[H.pg == g].reset_index(drop=True)
        A = np.column_stack(
            [AG(h.age), np.log(h.mv) / 0.5, h.lvl / 0.09, h.share / 0.25, h.L / 0.25, h.ts / 0.6]
        )
        sel = C[(C.pg == g) & (C.mins >= 450) & C.mv.notna()]
        for i, r in sel.iterrows():
            d = (
                (
                    A
                    - np.array(
                        [
                            float(AG(r.age)),
                            np.log(r.mv) / 0.5,
                            r.lvl / 0.09,
                            r.share / 0.25,
                            r.L / 0.25,
                            r.ts / 0.6,
                        ]
                    )
                )
                ** 2
            ).sum(1)
            d[h.player_id.values == i] = 99
            k = np.argsort(d)[:90]
            z = h.iloc[k].assign(d=d[k]).drop_duplicates("player_id").head(40)
            if i in old or r.lig != PL:
                CS[int(i)] = dict(
                    n=len(z),
                    up=n(z.mvd.mean(), 2),
                    ch=n(np.exp(z.ch.median()) - 1, 2),
                    rise=n((z.ch > np.log(1.25)).sum() / max(z.ch.notna().sum(), 1), 2),
                    top=[
                        [
                            q.sname if isinstance(q.sname, str) else q.name_,
                            n(q.age, 1),
                            LEAGUE[int(q.lig)],
                            int(q.t.year if q.t.month > 1 else q.t.year - 1),
                            n(q.mv, 0),
                            n(q.y_mv, 0),
                            LEAGUE.get(int(q.s_lig)) if q.s_lig == q.s_lig else None,
                            TN.get(q.s_team),
                            bool(q.s_team != q.team_id),
                            int(q.player_id),
                        ]
                        for q in z.rename(columns={"name": "name_"}).head(6).itertuples()
                    ],
                )
    V = pd.read_parquet(E / "values.parquet").sort_values("date")
    VH = {
        int(k): [[a, int(b)] for a, b in zip(g.date, g.value) if b > 0][::2]
        + [[g.date.iloc[-1], int(g.value.iloc[-1])]]
        for k, g in V[V.player_id.isin(C.index) | V.player_id.isin(old)].groupby("player_id")
    }
    TV = pd.read_parquet(E / "transfers.parquet").sort_values("date")
    TH = {
        int(k): [
            [a[:10], b, c, d, None if e != e else float(e)]
            for a, b, c, d, e in zip(g.date, g.from_club, g.to_club, g.fee_text, g.fee)
        ]
        for k, g in TV[TV.player_id.isin(C.index) | TV.player_id.isin(old)].groupby("player_id")
    }
    A = E / "app"
    A.mkdir(exist_ok=True)
    dump = lambda f, o: json.dump(
        o,
        open(A / f, "w"),
        ensure_ascii=False,
        separators=(",", ":"),
        default=lambda v: v.item() if hasattr(v, "item") else str(v),
    )
    dump("players.json", out)
    dump("cases.json", CS)
    dump("seasons.json", {int(k): v for k, v in SE.items()})
    dump("values.json", VH)
    dump("moves.json", TH)
    dump(
        "leagues.json",
        {
            int(a): dict(name=LEAGUE[a], L=round(float(b), 2))
            for a, b in pd.read_parquet(E / "leagues.parquet").set_index("id").L.items()
        },
    )
    o = pd.DataFrame(out)
    print(len(o), "gracze; ekstraklasa", o.ek.sum(), "rynek", (~o.ek).sum())
    print(
        o[o.ek][["lvl", "value", "q", "up", "roles"]].notna().sum().to_dict(),
        o[~o.ek][["lvl", "value", "q", "ppl", "roles", "club", "nat"]].notna().sum().to_dict(),
    )
    import os

    print({f: os.path.getsize(A / f) // 1024 for f in os.listdir(A)})


if __name__ == "__main__":
    main()
