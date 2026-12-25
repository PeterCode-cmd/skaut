"""Krok 12: ranking lig wobec Ekstraklasy i charakter gry. Wynik: data/engine/app/liga.json
Sila = wyceny skladow + wyniki w pucharach (strength.py). Sprawdzone na 1737 meczach miedzy ligami, takze czasowo (nauka na dawnych sezonach, test na pozniejszych):
dolozenie intensywnosci, tempa, wieku, celnosci podan i losow graczy po zmianie ligi nie zmniejsza bledu, wiec sa tylko opisem ligi, a nie skladnikiem sily.
"""

from .base import *
from sklearn.linear_model import LogisticRegression

TAU, SDM = 0.24, 1.65  # odchylenie sily ligi od tej z wycen; odchylenie wyniku jednego meczu


def cup(q, lam=2.0):
    i = pd.Index(sorted(set(q.cl) | set(q.ca)))
    A = np.zeros((len(q), len(i) + 1))
    r = np.arange(len(q))
    A[r, i.get_indexer(q.cl)] = 1
    A[r, i.get_indexer(q.ca)] = -1
    A[:, -1] = 1
    b = np.linalg.solve(A.T @ A + np.diag(np.r_[np.full(len(i), lam), 0.01]), A.T @ q.y.values)
    return pd.Series(b[:-1], index=i), b[-1], pd.Series(np.abs(A[:, :-1]).sum(0), index=i)


def main():
    T = pd.read_parquet(E / "leagues.parquet").set_index("id")
    e = pd.read_parquet(E / "euro_games.parquet")
    e["y"] = (e.gh - e.ga).clip(-4, 4) - (e.sh - e.sa)
    # test czasowy: trzy ostatnie sezony przewidziane tylko z wczesniejszych
    tr, te = e[e.season < C_.Y - 2], e[e.season >= C_.Y - 2]
    U, h, n = cup(tr)
    v = T.z_wartosci.reindex(U.index)
    ok = v.notna() & (n >= 10)
    l = np.polyfit(v[ok], U[ok], 1, w=np.sqrt(n[ok]))
    fv = v * l[0] + l[1]
    te = te[te.cl.isin(v.dropna().index) & te.ca.isin(v.dropna().index)]
    d = lambda s: s.reindex(te.cl).values - s.reindex(te.ca).values + h
    w = n / (n + 60)
    cr = lambda p: float(np.corrcoef(te.y, p)[0, 1])
    test = dict(n=len(te), wyceny=cr(d(fv)), puchary=cr(d(U)), razem=cr(d(w * U + (1 - w) * fv)))
    # roznica sil -> szansa wyniku przecietnych druzyn na neutralnym boisku, z prawdziwych meczow
    _, h, _ = cup(e)
    k = e[e.cl.isin(T.index) & e.ca.isin(T.index)]
    p = (T.L.reindex(k.cl).values - T.L.reindex(k.ca).values + k.sh - k.sa).values
    X = np.r_[p + h, -(p + h)].reshape(-1, 1)
    g = (k.gh - k.ga).values
    win = LogisticRegression(C=1e6).fit(X, np.r_[g > 0, g < 0])
    dr = LogisticRegression(C=1e6).fit(np.abs(p + h).reshape(-1, 1), g == 0)

    def odds(L):
        a = win.predict_proba([[-L]])[0, 1]
        b = win.predict_proba([[L]])[0, 1]
        c = dr.predict_proba([[abs(L)]])[0, 1]
        s = a + b + c
        return [
            round(100 * a / s),
            round(100 * c / s),
            round(100 * b / s),
        ]  # wygrana, remis, porazka druzyny z Ekstraklasy

    # bilans polskich klubow z ta liga
    q = pd.concat(
        [
            e[e.cl == PL].assign(o=lambda z: z.ca, g=lambda z: z.gh - z.ga),
            e[e.ca == PL].assign(o=lambda z: z.cl, g=lambda z: z.ga - z.gh),
        ]
    )
    B = {
        int(o): [int((z.g > 0).sum()), int((z.g == 0).sum()), int((z.g < 0).sum())]
        for o, z in q.groupby("o")
    }
    # charakter gry: ostatnie poltora sezonu
    c = [
        "match_id",
        "player_id",
        "competition_id",
        "date",
        "minutes",
        "touches",
        "tackles",
        "interceptions",
        "ground_duels_won_total",
        "aerial_duels_won_total",
        "fouls_committed",
        "passes_completed_total",
        "passes_completed",
        "long_balls_completed_total",
    ]
    x = pd.read_parquet(E / "pm.parquet", columns=c)
    x["date"] = pd.to_datetime(x.date)
    x = x[(x.date >= C_.S1) & x.touches.notna()]
    n_ = x.groupby("competition_id").match_id.nunique()
    g = x.groupby(["competition_id", "match_id"])[c[5:]].sum().groupby("competition_id").mean()
    b = pd.read_parquet(E / "born.parquet").born
    x["age"] = (x.date - x.player_id.map(b)).dt.days / 365.25
    z = x.dropna(subset=["age"])
    M = pd.read_parquet(E / "matches.parquet")
    M["date"] = pd.to_datetime(M.date)
    M = M[M.date >= C_.S1]
    C = pd.DataFrame(
        dict(
            tempo=g.touches,
            poj=g.ground_duels_won_total + g.aerial_duels_won_total,
            odb=(g.tackles + g.interceptions) / g.passes_completed_total * 100,
            cel=g.passes_completed / g.passes_completed_total * 100,
            dl=g.long_balls_completed_total / g.passes_completed_total * 100,
            faul=g.fouls_committed,
            wiek=z.groupby("competition_id").apply(lambda d: np.average(d.age, weights=d.minutes)),
            u21=z.groupby("competition_id").apply(
                lambda d: 100 * (d.minutes * (d.age < 21)).sum() / d.minutes.sum()
            ),
        )
    )
    C = C[n_.reindex(C.index) >= 100]
    f = P / "team_match_derived.parquet"
    C["odb"] = (
        np.nan
        if not f.is_file()
        else pd.read_parquet(f, columns=["competition_id", "date", "ppda_est"])
        .query('date>=@C_.S1.strftime("%Y-%m-%d")')
        .groupby("competition_id")
        .ppda_est.mean()
    )  # szacunek zgodny z oficjalnym PPDA Ekstraklasy: korelacja 0,73 na 938 meczach, mediany 11,3 i 11,0
    C["gole"] = (M.home_score + M.away_score).groupby(M.competition_id).mean()
    KOL = [
        ["tempo", "Kontakty z piłką na mecz", 0],
        ["poj", "Pojedynki na mecz", 0],
        ["odb", "Pressing: podania rywala na jedną akcję obronną", 1],
        ["cel", "Celność podań w %", 0],
        ["dl", "Długie podania w %", 0],
        ["faul", "Faule na mecz", 1],
        ["gole", "Gole na mecz", 2],
        ["wiek", "Średni wiek", 1],
        ["u21", "Minuty graczy poniżej 21 lat w %", 1],
    ]
    m = T.mecze.fillna(0)
    wp = m / (m + 60)
    var = wp**2 * SDM**2 / m.clip(lower=1) + (1 - wp) ** 2 * TAU**2
    R = []
    for i, r in T.sort_values("L", ascending=False).iterrows():
        sd = 0.0 if i == PL else float(np.sqrt(var[i] + var[PL]))
        R.append(
            dict(
                id=int(i),
                name=LEAGUE[i],
                L=round(float(r.L), 2),
                lo=round(float(r.L - 1.28 * sd), 2),
                hi=round(float(r.L + 1.28 * sd), 2),
                mv=round(float(r.mv)),
                cup=None if r.mecze != r.mecze or r.mecze < 20 else round(float(r.z_pucharow), 2),
                n=int(m[i]),
                pl=B.get(int(i)),
                odds=odds(float(r.L)) if i != PL else None,
                ch=[
                    (
                        None
                        if i not in C.index or C.at[i, k] != C.at[i, k]
                        else round(float(C.at[i, k]), d)
                    )
                    for k, _, d in KOL
                ],
            )
        )
    pos = next(j for j, r in enumerate(R) if r["id"] == PL) + 1
    out = dict(lig=R, kol=[k[1] for k in KOL], test=test, mecze=int(len(e)), miejsce=pos)
    json.dump(out, open(E / "app/liga.json", "w"), ensure_ascii=False, allow_nan=False)
    print("miejsce", pos, "z", len(R), test)
    for r in R:
        print(
            r["name"],
            r["L"],
            r["lo"],
            r["hi"],
            r["mv"],
            r["cup"],
            r["n"],
            r["pl"],
            r["odds"],
            r["ch"],
        )


if __name__ == "__main__":
    main()
