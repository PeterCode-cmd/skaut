"""Krok 1: z surowych plikow meczow i profili wyciaga wiek, wartosc, narodowosc, historie wycen i transfery."""

import gzip, json, glob, os, re, sys, concurrent.futures as cf, pandas as pd
from .czas import NOW
from .czas import _D

RAW = str(_D / "raw_scrape/fotmob") + "/"
OUT = str(_D / "engine") + "/"


def match(f):
    try:
        j = json.load(gzip.open(f))
    except Exception:
        return []
    pp = j.get("pageProps") or j
    L = (pp.get("content") or {}).get("lineup") or {}
    mid = int(re.search(r"(\d+)\.json", f)[1])
    out = []
    for side in ("homeTeam", "awayTeam"):
        t = L.get(side) or {}
        for k in ("starters", "subs", "unavailable"):
            for p in t.get(k) or []:
                u = p.get("unavailability") or {}
                out.append(
                    (
                        mid,
                        t.get("id"),
                        t.get("name"),
                        side == "homeTeam",
                        k,
                        p.get("id"),
                        p.get("name"),
                        p.get("age"),
                        p.get("marketValue"),
                        p.get("countryName"),
                        p.get("usualPlayingPositionId"),
                        p.get("positionId"),
                        u.get("type") if isinstance(u, dict) else None,
                        u.get("expectedReturn") if isinstance(u, dict) else None,
                    )
                )
    return out


def chunk(fs):
    r = []
    for f in fs:
        r += match(f)
    return r


def main():
    os.makedirs(OUT, exist_ok=True)
    if (_D / "processed/gotowe_squad_match.parquet").is_file():  # demo: tabele sa juz wyciagniete
        for n in ("squad_match", "values", "transfers", "profiles"):
            pd.read_parquet(_D / f"processed/gotowe_{n}.parquet").to_parquet(OUT + n + ".parquet")
        return
    fs = sorted(glob.glob(RAW + "matches/*.json.gz"))
    C = [fs[i : i + 400] for i in range(0, len(fs), 400)]
    with cf.ProcessPoolExecutor(6) as p:
        R = [x for r in p.map(chunk, C) for x in r]
    D = pd.DataFrame(
        R,
        columns="match_id team_id team home role player_id name age mv country usual_pos position_id unav unav_ret".split(),
    )
    D["player_id"] = pd.to_numeric(D.player_id, errors="coerce")
    D = D.dropna(subset=["player_id"])
    D["mv"] = pd.to_numeric(D.mv, errors="coerce")
    D["age"] = pd.to_numeric(D.age, errors="coerce")
    D.unav_ret = D.unav_ret.astype(str)
    from .merge import POZNE

    D = D[~D.match_id.isin(POZNE)]
    D.to_parquet(OUT + "squad_match.parquet")
    print(
        "mecze",
        len(fs),
        "wiersze",
        len(D),
        "z wiekiem",
        D.age.notna().mean().round(3),
        "z wartoscia",
        D.mv.notna().mean().round(3),
        D.role.value_counts().to_dict(),
    )
    V = []
    T = []
    I = []
    K = []
    for f in glob.glob(RAW + "players/*.json.gz"):
        try:
            d = json.load(gzip.open(f))
        except Exception:
            continue
        d = (d.get("pageProps") or d).get("data") or {}
        i = d.get("id")
        if not i:
            continue
        for v in (d.get("marketValues") or {}).get("values") or []:
            V.append(
                (
                    i,
                    v["date"][:10],
                    v["value"],
                    v.get("lowerBound"),
                    v.get("upperBound"),
                    v.get("teamId"),
                    v.get("teamName"),
                )
            )
        for t in d.get("transfers") or []:
            fe = t.get("fee") or {}
            T.append(
                (
                    i,
                    d.get("name"),
                    t.get("transferDate"),
                    t.get("fromClubId"),
                    t.get("fromClub"),
                    t.get("toClubId"),
                    t.get("toClub"),
                    fe.get("feeText"),
                    fe.get("value"),
                    bool(t.get("onLoan")),
                    (
                        (t.get("transferType") or {}).get("text")
                        if isinstance(t.get("transferType"), dict)
                        else None
                    ),
                    t.get("marketValue"),
                )
            )
        x = d.get("traits") or {}
        K += [(i, x.get("title"), a["key"], a["value"]) for a in x.get("items") or []]
        pt = d.get("primaryTeam") or {}
        I.append(
            (
                i,
                d.get("name"),
                (d.get("birthDate") or {}).get("utcTime", "")[:10],
                pt.get("teamId"),
                pt.get("teamName"),
                pt.get("onLoan"),
                (d.get("contractEnd") or {}).get("utcTime", "")[:10],
                d.get("status"),
            )
        )
    V = [v for v in V if v[1] <= str(NOW.date())]
    pd.DataFrame(V, columns="player_id date value lo hi team_id team".split()).to_parquet(
        OUT + "values.parquet"
    )
    pd.DataFrame(
        T,
        columns="player_id name date from_id from_club to_id to_club fee_text fee loan type mv".split(),
    ).to_parquet(OUT + "transfers.parquet")
    pd.DataFrame(
        I, columns="player_id name born team_id team on_loan contract status".split()
    ).to_parquet(OUT + "profiles.parquet")
    pd.DataFrame(K, columns="player_id title key value".split()).to_parquet(OUT + "traits.parquet")
    print(
        "wyceny",
        len(V),
        "graczy",
        len({v[0] for v in V}),
        "transfery",
        len(T),
        "z kwota",
        sum(t[8] is not None for t in T),
    )


if __name__ == "__main__":
    main()
