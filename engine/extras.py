"""Krok 8b: europejskie puchary i historia urazow graczy z panelu. Oba osobno od ligi: nie zmieniaja poziomu ani percentyli.
Wynik: data/engine/app/extras.json  {id: {cup:{m,g,a,ap}, cs:[wiersze sezonow], inj:{d12,g12,days,n}, ih:[[od,do,uraz,dni,mecze]]}}
"""

import os, re
from .base import *
from .merge import EUR

PAGES = D / "raw_scrape/transfermarkt/injuries"
# od najbardziej szczegolowych; opis angielski z Transfermarkt -> krotka nazwa po polsku
PLN = [
    (r"cruciate", "uraz więzadeł krzyżowych"),
    (r"menisc", "uraz łąkotki"),
    (r"achilles", "uraz ścięgna Achillesa"),
    (r"hamstring", "uraz mięśnia dwugłowego uda"),
    (r"syndesm|ankle lig|outer lig", "uraz więzadeł kostki"),
    (r"ankle", "uraz kostki"),
    (r"metatars", "złamanie kości śródstopia"),
    (r"collar", "złamanie obojczyka"),
    (r"(broken|fracture).*(foot|toe|heel)|(foot|toe).*fracture", "złamanie w stopie"),
    (r"fibula|tibia|shin.*frac|leg.*frac|broken leg", "złamanie nogi"),
    (
        r"(broken|fracture).*(arm|hand|finger|wrist|elbow)|metacarp|(arm|hand|finger|wrist).*fracture",
        "złamanie ręki",
    ),
    (r"rib", "uraz żeber"),
    (r"(nose|nasal|jaw|cheek|facial|face|orbital|skull|zygomatic)", "uraz twarzy"),
    (r"broken|fracture", "złamanie"),
    (r"knee.*lig|lig.*knee|collateral", "uraz więzadeł kolana"),
    (r"knee|patella", "uraz kolana"),
    (r"adductor|groin|pubalg|pubic|inguinal", "uraz pachwiny"),
    (r"calf", "uraz łydki"),
    (r"thigh|dead leg|gluteal", "uraz uda"),
    (r"hernia|disc|back|lumb|spine|vertebr|sciat", "uraz pleców"),
    (r"shoulder|acromio", "uraz barku"),
    (r"hip", "uraz biodra"),
    (r"heel", "uraz pięty"),
    (r"shin", "uraz goleni"),
    (r"foot|toe|plantar|sole", "uraz stopy"),
    (r"arm|hand|finger|wrist|elbow", "uraz ręki"),
    (r"concuss|head|cerebr", "uraz głowy"),
    (r"eye", "uraz oka"),
    (r"covid|corona", "COVID-19"),
    (
        r"\bill\b|flu|cold|virus|infect|fever|angina|bronch|pneumon|gastr|stomach|append|tonsil|mono",
        "choroba",
    ),
    (r"musc|strain|tear|fiber|fibre", "uraz mięśniowy"),
    (r"ligament|tendon|sprain|capsul", "uraz więzadeł lub ścięgien"),
    (r"surger|operation", "operacja"),
    (r"rest|fitness|fatigue|exhaust|training", "przerwa bez urazu"),
    (r"knock|bruise|contus|hematom|cut|wound|lacer", "stłuczenie"),
]


def name(t):
    t = str(t).lower()
    return next((p for r, p in PLN if re.search(r, t)), "uraz nieokreślony")


def main():
    PL_ = json.load(open(E / "app/players.json"))
    I = {p["id"] for p in PL_}
    t0 = NOW - pd.Timedelta(days=365)
    O = {}
    x = pd.read_parquet(E / "cups_pm.parquet")
    x = x[x.player_id.isin(I) & (x.date <= NOW)]
    m = pd.read_parquet(E / "cups_matches.parquet")
    TN = {**dict(zip(m.home_id, m.home)), **dict(zip(m.away_id, m.away))}
    n = lambda v, d: None if v != v else round(float(v), d)
    x = x.sort_values("date")
    for (i, s, c), g in x.groupby(["player_id", "season", "competition_id"]):
        O.setdefault(int(i), {}).setdefault("cs", []).append(
            [
                s,
                EUR[int(c)],
                len(g),
                int(g.minutes.sum()),
                int(g.goals.sum()),
                int(g.assists.sum()),
                n(g.xg.sum(), 1),
                n(g.xa.sum(), 1),
                n(g.rating.mean(), 2),
                TN.get(g.team_id.iloc[-1]),
            ]
        )
    y = (
        x[x.date >= t0]
        .groupby("player_id")
        .agg(
            m=("minutes", "sum"), g=("goals", "sum"), a=("assists", "sum"), ap=("match_id", "size")
        )
    )
    for i, r in y.iterrows():
        O.setdefault(int(i), {})["cup"] = {k: int(r[k]) for k in ("m", "g", "a", "ap")}
    # Puchar Polski z 90minut: gracz rozpoznany przez id_map
    q = pd.read_parquet(P / "id_map.parquet")
    q = q[q.id90.notna()].drop_duplicates("id90")
    fm = dict(zip(q.id90.astype(int), q.player_id.astype(int)))
    z = moze(
        P / "pp_player_match.parquet", "match_id player_id season date team_name minutes goals"
    )
    z = z[z.minutes > 0]
    z["pid"] = z.player_id.map(fm)
    z = z[z.pid.isin(I)].sort_values("date")
    z["date"] = pd.to_datetime(z.date)
    for (i, s), g in z.groupby(["pid", "season"]):
        O.setdefault(int(i), {}).setdefault("cs", []).append(
            [
                s,
                "Puchar Polski",
                len(g),
                int(g.minutes.sum()),
                int(g.goals.sum()),
                None,
                None,
                None,
                None,
                g.team_name.iloc[-1],
            ]
        )
    for i, m_ in z[z.date >= t0].groupby("pid").minutes.sum().items():
        O.setdefault(int(i), {}).setdefault("cup", dict(m=0, g=0, a=0, ap=0))["pp"] = int(m_)
    # urazy: strona pobrana bez wpisow = sprawdzony i zdrowy; brak strony = nie wiemy
    t = pd.read_parquet(P / "tm_injuries.parquet")
    t["tm_id"] = t.tm_id.astype(int)
    t = t[t.date_from.notna()]
    im = pd.read_parquet(P / "id_map.parquet")
    tm = dict(zip(t.player_id.astype(int), t.tm_id))
    seen = (
        {int(f.split(".")[0]) for f in os.listdir(PAGES) if f.split(".")[0].isdigit()}
        if PAGES.is_dir()
        else set()
    )
    from .osoby import mapowanie

    mp = mapowanie()
    for i, k in zip(mp.player_id, mp.tm_id):
        tm.setdefault(int(i), int(k))
    ok = {i for i, k in tm.items() if k in seen and i in I}
    t["a"] = pd.to_datetime(t.date_from)
    t["b"] = pd.to_datetime(t.date_to).fillna(NOW).clip(upper=NOW)
    t = t[t.player_id.isin(ok) & ~(t.a > NOW)].sort_values("a")
    t["pl"] = t.injury.map(name)
    G_ = {int(k): g for k, g in t.groupby("player_id")}
    for i in ok:
        g = G_.get(i)
        o = O.setdefault(i, {})
        if g is None:
            o["inj"] = dict(d12=0, g12=0, days=0, n=0)
            continue
        q = g[g.pl != "przerwa bez urazu"]
        ln = (q.b - q.a).dt.days.clip(lower=1)
        ov = (q.b - q.a.clip(lower=t0)).dt.days.clip(lower=0)
        ov = np.minimum(ov, ln)
        o["inj"] = dict(
            d12=int(min(ov.sum(), 365)),
            g12=int(round(float((q.games_missed.fillna(0) * ov / ln).sum()))),
            days=int(ln.sum()),
            n=int((ln >= 7).sum()),
        )
        o["ih"] = [
            [
                str(r.a)[:10],
                str(r.b)[:10] if isinstance(r.date_to, str) else None,
                r.pl,
                int((r.b - r.a).days),
                None if r.games_missed != r.games_missed else int(r.games_missed),
            ]
            for r in g.itertuples()
        ][::-1]
    # oficjalne xG Ekstraklasy 2020/21-2024/25, ktorego nie ma FotMob. Sezon 2019/20 w pliku to kopia biezacego, wiec go pomijamy;
    # gracze z dwoma klubami w sezonie maja zdublowane sumy, wiec tez ich nie bierzemy
    f = P / "ekstraklasa_player_stats.parquet"
    if f.is_file():
        from scout.common import norm

        s = pd.read_parquet(
            f,
            columns=[
                "season",
                "name",
                "lastName",
                "birth_date",
                "mins_played",
                "expected_goals",
                "expected_assists",
            ],
        )
        B_ = pd.read_parquet(E / "born.parquet").born
        by = {}
        for k in PL_:
            if k["id"] in B_.index:
                by.setdefault(str(B_[k["id"]])[:10], []).append(
                    (k["id"], set(norm(k["name"]).split()))
                )

        def fid(d, a, b):  # ta sama data urodzenia i wspolne nazwisko; niejednoznaczne odrzucamy
            w = {v for v in (norm(str(a)) + " " + norm(str(b))).split() if len(v) >= 3}
            z = [i for i, n in by.get(str(d)[:10], []) if n & w]
            return z[0] if len(z) == 1 else np.nan

        s["fotmob_player_id"] = [fid(d, a, b) for d, a, b in zip(s.birth_date, s.name, s.lastName)]
        s = s[
            s.season.between("2020-2021", "2024-2025")
            & s.fotmob_player_id.notna()
            & s.mins_played.gt(0)
        ]
        s = s[~s.duplicated(["season", "fotmob_player_id"], keep=False)]
        for r in s.itertuples():
            if int(r.fotmob_player_id) in I:
                O.setdefault(int(r.fotmob_player_id), {}).setdefault("ox", {})[
                    r.season.replace("-", "/")
                ] = [
                    int(r.mins_played),
                    (
                        round(float(r.expected_goals or 0), 1)
                        if r.expected_goals == r.expected_goals
                        else 0.0
                    ),
                    (
                        round(float(r.expected_assists), 1)
                        if r.expected_assists == r.expected_assists
                        else None
                    ),
                ]
        print("oficjalne xG: sezony", len(s), "graczy", s.fotmob_player_id.nunique())
    json.dump(O, open(E / "app/extras.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print(
        "puchary",
        sum("cup" in o for o in O.values()),
        "graczy w ostatnim roku; urazy sprawdzone",
        len(ok),
        "z historia",
        sum("ih" in o for o in O.values()),
    )
    print(t.pl.value_counts().to_dict())


if __name__ == "__main__":
    main()
