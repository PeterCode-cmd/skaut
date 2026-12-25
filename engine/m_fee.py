"""Krok 8c: ile gracz naprawde moze kosztowac. Wyceny FotMob i Transfermarkt razem trafiaja w prawdziwe kwoty lepiej niz kazda osobno; do tego wiek.
Wynik: data/engine/app/fee.json {id:{f:[dol,srodek,gora], tm:[wycena,data]}} i fee_report.json z testem na pozniejszych transferach.
"""

from .base import *


def tm_ids(pelne=True):
    """gracz FotMob -> id Transfermarkt: ta sama data urodzenia i nazwisko (engine/osoby.py).
    pelne=False: tylko tabele wejsciowe. Pelne mapowanie czyta app/players.json, wiec przed krokiem export dawaloby wynik zalezny od poprzedniego przebiegu
    """
    a = pd.read_parquet(P / "tm_injuries.parquet", columns=["player_id", "tm_id"])
    b = pd.read_parquet(P / "id_map.parquet", columns=["player_id", "tm_id"]).dropna()
    L = [a, b]
    if pelne:
        from .osoby import mapowanie

        L.append(mapowanie())
    return pd.concat(L).astype("int64").drop_duplicates("player_id")


def X(d, two):
    a = ((d.age - 25) / 5).values
    c = [np.ones(len(d)), np.log(d.fm)] + ([np.log(d.tmv)] if two else []) + [a, a**2]
    return np.column_stack(c)


def main():
    tv = pd.read_csv(
        D / "raw/player_valuations.csv.gz", usecols=["player_id", "date", "market_value_in_eur"]
    ).rename(columns={"player_id": "tm_id", "market_value_in_eur": "tmv"})
    tv["date"] = pd.to_datetime(tv.date)
    tv = tv[tv.tmv > 0].merge(tm_ids(), on="tm_id")
    b = pd.read_parquet(E / "born.parquet").born
    T = pd.read_parquet(E / "transfers.parquet")
    T["date"] = pd.to_datetime(T.date).dt.tz_localize(None)
    T = T[(T.fee > 0) & (T.date >= "2022-07-01") & (T.date <= NOW)].drop_duplicates(
        ["player_id", "date"]
    )
    V = pd.read_parquet(E / "squad_match.parquet", columns=["match_id", "player_id", "mv"]).merge(
        pd.read_parquet(E / "matches.parquet", columns=["match_id", "date"]).assign(
            date=lambda d: pd.to_datetime(d.date)
        ),
        on="match_id",
    )
    V = V[V.mv > 0]  # wycena z dnia meczu, a nie z pozniej poprawianej historii
    c = lambda d, k: d.assign(
        date=d.date.astype("datetime64[ns]"), player_id=d.player_id.astype("int64")
    )[["date", "player_id"] + k].sort_values("date")
    k = c(T.assign(date=T.date - pd.Timedelta(days=5)), ["fee", "from_id", "to_id"])
    k = pd.merge_asof(
        k,
        c(V, ["mv"]).rename(columns={"mv": "fm"}),
        on="date",
        by="player_id",
        tolerance=pd.Timedelta(days=200),
    )
    k = pd.merge_asof(
        k, c(tv, ["tmv"]), on="date", by="player_id", tolerance=pd.Timedelta(days=300)
    )
    k["age"] = (k.date - k.player_id.map(b)).dt.days / 365.25
    k = k[(k.fm > 0) & k.age.notna()].reset_index(drop=True)
    y = np.log(k.fee)
    tw = k.tmv.notna()
    fit = lambda i, two: np.linalg.lstsq(X(k[i], two), y[i], rcond=None)[0]
    cut = k.date < C_.PELNE
    te = ~cut & tw
    a1, a2 = fit(cut, False), fit(cut & tw, True)
    e0 = y - np.log(k.fm)
    e0 -= e0[cut].median()
    e1 = y[te] - X(k[te], False) @ a1
    e2 = y[te] - X(k[te], True) @ a2
    q = np.quantile(y[cut & tw] - X(k[cut & tw], True) @ a2, [0.25, 0.75])
    ek = set(
        pd.read_parquet(E / "matches.parquet", columns=["competition_id", "home_id"])
        .query("competition_id==196")
        .home_id
    )
    s = (k.from_id.isin(ek) | k.to_id.isin(ek))[te]
    R = dict(
        n_uczenie=int(cut.sum()),
        n_test=int(te.sum()),
        blad=dict(
            sama_wycena=float(e0[te].abs().mean()),
            fotmob_wiek=float(e1.abs().mean()),
            oba=float(e2.abs().mean()),
        ),
        blad_ek=dict(
            sama_wycena=float(e0[te][s].abs().mean()), oba=float(e2[s].abs().mean()), n=int(s.sum())
        ),
        polowa=float(((e2 >= q[0]) & (e2 <= q[1])).mean()),
    )
    al = pd.Series(True, index=k.index)
    m1, m2 = fit(al, False), fit(tw, True)
    q1 = np.quantile(y - X(k, False) @ m1, [0.25, 0.5, 0.75])
    q2 = np.quantile(y[tw] - X(k[tw], True) @ m2, [0.25, 0.5, 0.75])
    r2 = y[tw] - X(k[tw], True) @ m2
    R["ek_przesuniecie"] = {
        n: float(np.exp(r2[i[tw]].median()))
        for n, i in (
            ("zakup", k.to_id.isin(ek) & ~k.from_id.isin(ek)),
            ("sprzedaz", k.from_id.isin(ek) & ~k.to_id.isin(ek)),
        )
    }
    Pl = pd.DataFrame(
        [(p["id"], p["value"], p["age"]) for p in json.load(open(E / "app/players.json"))],
        columns=["player_id", "fm", "age"],
    )
    l = tv.sort_values("date").drop_duplicates("player_id", keep="last").set_index("player_id")
    l = l[l.date >= NOW - pd.Timedelta(days=300)]
    Pl["tmv"] = Pl.player_id.map(l.tmv)
    O = {}
    for i, r in Pl.set_index("player_id").iterrows():
        o = {}
        if r.fm == r.fm and r.fm and r.age == r.age:
            d = pd.DataFrame([r]).astype(float)
            two = r.tmv == r.tmv
            m, q = (m2, q2) if two else (m1, q1)
            o["f"] = [int(round(float(np.exp((X(d, two) @ m)[0] + v)), -3)) for v in q]
        if r.tmv == r.tmv:
            o["tm"] = [int(r.tmv), str(l.date[i])[:10]]
        if o:
            O[int(i)] = o
    json.dump(O, open(E / "app/fee.json", "w"), separators=(",", ":"))
    json.dump(R, open(E / "fee_report.json", "w"), indent=1)
    print(R)
    print("kwoty", len(O), "z wycena TM", sum("tm" in v for v in O.values()))


if __name__ == "__main__":
    main()
