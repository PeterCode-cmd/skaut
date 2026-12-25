"""Kadry Ekstraklasy z tabel, ktore sie odswiezaja. Zastepuje dawny data/scout/app.json, liczony raz.
1. Kluby: te, ktore w biezacym sezonie graja w Ekstraklasie (z meczow), a nie lista z pliku.
2. Gracze: oficjalna kadra klubu (data/processed/squads.parquet) oraz kazdy, kto w 45 dni przed ostatnia kolejka zagral albo byl w kadrze meczowej co najmniej 3 razy.
   Oficjalna lista pomija m.in. zgloszonych do drugiej druzyny. Klub bez listy (beniaminek) dostaje cala kadre z meczow.
3. Wypada, kto byl juz w kadrze meczowej tego klubu, ale jego profil wskazuje dzis inny klub, a do tego: gral potem gdzie indziej, odszedl wedlug transferow
   albo od 45 dni nie bylo go w kadrze. Sam profil nie wystarcza, bo wypadaliby wracajacy z wypozyczen. Bez klubu w profilu: wypada, jesli nie bylo go w kadrze od poczatku sezonu.
Wynik: slownik graczy dla export.py, data/engine/app/kadry.json (numery, ostatnie mecze) i data/engine/kadry_report.json (jak swieza jest lista).
"""

from .base import *
from scout.common import TM_POS, FM_POS, GROUPS

OKNO, MIN_KADR = 45, 3
POZ = {
    "Left-Back": "Lewy obrońca",
    "Right-Back": "Prawy obrońca",
    "Left Back": "Lewy obrońca",
    "Right Back": "Prawy obrońca",
    "Left Wing-Back": "Lewy wahadłowy",
    "Right Wing-Back": "Prawy wahadłowy",
    "Centre-Back": "Środkowy obrońca",
    "Center Back": "Środkowy obrońca",
    "Defensive Midfield": "Defensywny pomocnik",
    "Defensive Midfielder": "Defensywny pomocnik",
    "Central Midfield": "Środkowy pomocnik",
    "Central Midfielder": "Środkowy pomocnik",
    "Attacking Midfield": "Ofensywny pomocnik",
    "Attacking Midfielder": "Ofensywny pomocnik",
    "Left Winger": "Lewy skrzydłowy",
    "Right Winger": "Prawy skrzydłowy",
    "Left Midfield": "Lewy pomocnik",
    "Right Midfield": "Prawy pomocnik",
    "Left Midfielder": "Lewy pomocnik",
    "Right Midfielder": "Prawy pomocnik",
    "Centre-Forward": "Napastnik",
    "Striker": "Napastnik",
    "Second Striker": "Cofnięty napastnik",
    "Goalkeeper": "Bramkarz",
    "Keeper": "Bramkarz",
}
ok = lambda v: v is not None and v == v and v != ""


def sklady():
    """obecnosc w kadrach meczowych tego sezonu, wszystkie ligi w panelu"""
    m = pd.read_parquet(
        E / "matches.parquet",
        columns=["match_id", "date", "competition_id", "home_id", "home", "away_id", "away"],
    )
    m["date"] = pd.to_datetime(m.date)
    s = pd.read_parquet(
        E / "squad_match.parquet",
        columns=[
            "match_id",
            "team_id",
            "team",
            "role",
            "player_id",
            "name",
            "country",
            "usual_pos",
            "position_id",
        ],
    )
    s = s[(s.role != "unavailable") & (s.player_id > 0)].merge(
        m[["match_id", "date", "competition_id"]], on="match_id"
    )
    return m, s.sort_values(["date", "match_id"], kind="stable")


def wybierz(of, m, s, C, T, PR, okno=OKNO, ile=MIN_KADR):
    """{id gracza: id klubu}, powody dopisania i usuniecia. of = oficjalne listy (player_id -> team_id)"""
    l = m[(m.competition_id == PL) & (m.date >= C_.S0)]
    if l.empty:
        l = m[(m.competition_id == PL) & (m.date >= C_.S1)]
    kl = set(l.home_id) | set(l.away_id)
    kon = l.date.max()
    ost = s.drop_duplicates("player_id", keep="last").set_index("player_id")
    w = s[(s.competition_id == PL) & (s.date >= kon - pd.Timedelta(days=okno)) & (s.date <= kon)]
    n = w.groupby(["player_id", "team_id"]).size()
    gra = C[
        (C.lig == PL)
        & (C.mins >= 90)
        & (pd.to_datetime(C["last"]) >= kon - pd.Timedelta(days=okno))
    ]
    gra = dict(zip(gra.player_id, gra.team_id))
    o = {int(i): int(t) for i, t in of.items() if t in kl}
    wyp = []
    LT = (
        T[(T.date <= NOW)]
        .sort_values("date", kind="stable")
        .drop_duplicates("player_id", keep="last")
        .set_index("player_id")
    )
    zt = s.groupby(["player_id", "team_id"]).date.max()
    for i, t in list(o.items()):
        if i not in PR.index:
            continue
        z = zt.get((i, t))
        gdzie = PR[i]
        bez = gdzie != gdzie or gdzie is None
        if gdzie == t or z is None:
            continue  # profil potwierdza klub albo nowy gracz, ktorego jeszcze nie widzielismy w kadrze
        inny = i in ost.index and ost.team_id[i] != t and ost.date[i] > z
        od = i in LT.index and LT.from_id[i] == t and LT.to_id[i] != t and LT.date[i] > z
        dawno = z < kon - pd.Timedelta(days=okno)
        if (inny or od or dawno) if not bez else z < l.date.min():
            wyp.append(
                (
                    i,
                    t,
                    (
                        "gra w innym klubie"
                        if inny
                        else (
                            "odszedl"
                            if od
                            else "bez klubu" if bez else "dawno poza kadra, profil w innym klubie"
                        )
                    ),
                )
            )
            del o[i]
    usun = {i for i, _, _ in wyp}
    dop = []
    for (i, t), k in n.items():
        i, t = int(i), int(t)
        if i in o or i in usun or t not in kl or ost.team_id[i] != t:
            continue
        if k >= ile or gra.get(i) == t:
            o[i] = t
            dop.append((i, t, int(k)))
    return o, dop, wyp, kl, n


def main(C=None):
    C = pd.read_pickle(E / "cur.pkl") if C is None else C
    m, s = sklady()
    f = P / "squads.parquet"
    S = pd.read_parquet(f).drop_duplicates("player_id").set_index("player_id")
    T = pd.read_parquet(E / "transfers.parquet")
    T["date"] = pd.to_datetime(T.date).dt.tz_localize(None)
    o, dop, wyp, kl, n = wybierz(
        S.team_id,
        m,
        s,
        C,
        T,
        pd.read_parquet(E / "profiles.parquet")
        .drop_duplicates("player_id")
        .set_index("player_id")
        .team_id,
    )
    sc = set(S.team_id)
    l = m.sort_values("date")
    TN = {**dict(zip(l.home_id, l.home)), **dict(zip(l.away_id, l.away))}
    TN.update(S.drop_duplicates("team_id").set_index("team_id").team_name.to_dict())
    pl = pd.read_parquet(P / "players.parquet").drop_duplicates("player_id").set_index("player_id")
    B = pd.read_parquet(E / "born.parquet").born
    ost = s.drop_duplicates("player_id", keep="last").set_index("player_id")
    cv = C.drop_duplicates("player_id").set_index("player_id").value
    pg = C.drop_duplicates("player_id").set_index("player_id").pg.dropna().to_dict()
    V = pd.read_parquet(E / "values.parquet", columns=["player_id", "date", "value"])
    V = (
        V[V.value > 0]
        .sort_values("date")
        .drop_duplicates("player_id", keep="last")
        .set_index("player_id")
        .value
    )
    from .detail import tm_match

    pc = pd.read_csv(D / "raw/players.csv.gz", usecols=["player_id", "sub_position", "foot"])
    nm = {i: S["name"][i] if i in S.index else ost["name"][i] for i in o}
    _, R = tm_match(list(o), nm, {i: B[i] for i in o if i in B.index and B[i] == B[i]})
    K = {}
    for i, t in o.items():
        q, p, z = (d.loc[i] if i in d.index else {} for d in (S, pl, ost))
        g = lambda d, k: d[k] if len(d) and ok(d.get(k)) else None
        tp = pc.sub_position.get(R.get(i))
        tp = tp if ok(tp) else None
        fp = g(q, "position") or g(p, "position")
        grp = (
            pg.get(i)
            or TM_POS.get(tp)
            or (FM_POS.get(fp) if fp not in ("Defender", "Midfielder", "Attacker") else None)
            or (slot(z["position_id"]) if len(z) and ok(z["position_id"]) else None)
            or FM_POS.get(fp)
            or {0: "GK", 1: "CB", 2: "CM", 3: "ST"}.get(g(z, "usual_pos"), "CM")
        )
        b = B.get(i)
        v = cv.get(i)
        v = v if ok(v) else V.get(i)
        v = v if ok(v) else g(p, "market_value_eur")
        con = g(p, "contract_end")
        K[i] = dict(
            id=i,
            name=nm[i],
            age=round((NOW - b).days / 365.25, 1) if ok(b) else None,
            grp=grp,
            position=next(
                (POZ[x] for x in (tp, fp) if x in POZ and (TM_POS.get(x) or FM_POS.get(x)) == grp),
                None,
            )
            or next((POZ[x] for x in (tp, fp) if x in POZ), GROUPS[grp]),
            club=TN[t],
            team=t,
            nat=g(q, "nationality") or g(p, "nationality") or g(z, "country"),
            foot=g(p, "foot"),
            height=float(h) if (h := g(q, "height_cm") or g(p, "height_cm")) else None,
            contract=str(con)[:10] if con else None,
            value=float(v) if ok(v) and v > 0 else None,
        )
    # numery: ostatni sklad meczowy w obecnym klubie, potem oficjalna lista
    L = pd.concat(
        [
            pd.read_parquet(
                P / f"{x}.parquet", columns=["match_id", "team_id", "player_id", "shirt_number"]
            )
            for x in ("lineups", "topleagues_lineups")
            if (P / f"{x}.parquet").is_file()
        ]
    ).merge(m[["match_id", "date"]], on="match_id")
    L = (
        L[L.shirt_number.notna()]
        .sort_values(["date", "match_id"], kind="stable")
        .drop_duplicates("player_id", keep="last")
    )
    NR = {int(i): [int(t), int(a)] for i, t, a in zip(L.player_id, L.team_id, L.shirt_number)}
    for i, t in o.items():
        if NR.get(i, [None])[0] != t:
            NR.pop(i, None)
            if i in S.index and ok(S.shirt_number[i]) and S.team_id[i] == t:
                NR[i] = [t, int(S.shirt_number[i])]
    # mecze ligowe tego sezonu, w kolejnosci dat
    x = pd.read_parquet(
        E / "player_match.parquet",
        columns=["match_id", "player_id", "team_id", "minutes", "rating", "goals", "assists"],
    )
    x = x[x.player_id.isin(o) & (x.minutes > 0)].merge(
        pd.read_parquet(
            E / "matches.parquet",
            columns=[
                "match_id",
                "competition_id",
                "date",
                "round",
                "home_id",
                "home",
                "away_id",
                "away",
                "home_score",
                "away_score",
            ],
        ),
        on="match_id",
    )
    x["date"] = pd.to_datetime(x.date)
    x = x[(x.competition_id == PL) & (x.date >= C_.S0)].sort_values(
        ["date", "match_id"], kind="stable"
    )
    i0 = lambda v: int(v) if v == v else 0
    FO = {}
    for r in x.itertuples():
        h = r.team_id == r.home_id
        FO.setdefault(int(r.player_id), []).append(
            dict(
                date=str(r.date)[:10],
                round=str(r.round),
                opp=r.away if h else r.home,
                home=bool(h),
                res=f"{int(r.home_score)}:{int(r.away_score)}",
                min=int(r.minutes),
                rating=round(float(r.rating), 2) if r.rating == r.rating else None,
                g=i0(r.goals),
                a=i0(r.assists),
            )
        )
    (E / "app").mkdir(exist_ok=True)
    json.dump(
        dict(nr=NR, mecze=FO),
        open(E / "app/kadry.json", "w"),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    # swiezosc listy: jaka czesc graczy z ostatnich kadr meczowych jest na oficjalnej liscie tego samego klubu
    z = n[n >= MIN_KADR].reset_index()
    z["of"] = [S.team_id.get(i) == t for i, t in zip(z.player_id, z.team_id)]
    sw = {TN[t]: round(float(v), 2) for t, v in z.groupby("team_id").of.mean().items()}
    R_ = dict(
        graczy=len(K),
        z_listy=len(K) - len(dop),
        dopisani=[[K[i]["name"], K[i]["club"], k] for i, _, k in dop],
        usunieci=[[S["name"][i], TN.get(t), w] for i, t, w in wyp],
        kluby_bez_listy=[TN[t] for t in kl - sc],
        kluby_spoza_ligi=[TN.get(t, str(t)) for t in sc - kl],
        swiezosc=sw,
        uwaga=[k for k, v in sw.items() if v < 0.75],
    )
    json.dump(R_, open(E / "kadry_report.json", "w"), ensure_ascii=False, indent=1)
    print(
        "kadry",
        {k: v for k, v in R_.items() if k != "swiezosc"},
        "najslabsza swiezosc",
        sorted(sw.items(), key=lambda v: v[1])[:3],
    )
    if R_["uwaga"]:
        print("UWAGA: lista kadr wyglada na nieaktualna dla", R_["uwaga"])
    return K


if __name__ == "__main__":
    main()
