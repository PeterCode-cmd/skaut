"""Krok 0: scala zebrane tabele w jedna baze ligowa i osobno puchary.
Ligi: tabele glowne + Premier League i LaLiga (topleagues_*). Puchary europejskie (cups_*) zostaja osobno, zeby nie zmieniac porownan w obrebie ligi.
Wynik: data/engine/{matches,player_match,shots,cups_pm}.parquet"""

from .base import *

EUR = {42: "Liga Mistrzów", 73: "Liga Europy", 10216: "Liga Konferencji"}


def przed(d):
    """tylko mecze rozegrane przed dniem, na ktory liczymy (wazne przy SCOUT_DATE)"""
    return d[pd.to_datetime(d.date) < NOW] if "date" in d else d[~d.match_id.isin(POZNE)]


def pozne():
    q = [
        pd.read_parquet(f, columns=["match_id", "date"])
        for f in (
            P / "matches.parquet",
            P / "topleagues_matches.parquet",
            P / "cups_matches.parquet",
        )
        if f.is_file()
    ]
    q = pd.concat(q)
    return set(q[pd.to_datetime(q.date) >= NOW].match_id)


POZNE = pozne()


def both(n, key):
    a = pd.read_parquet(P / f"{n}.parquet")
    f = P / f"topleagues_{n}.parquet"
    if not f.is_file():
        return przed(a)
    b = pd.read_parquet(f)
    b = b[[c for c in b if c in a.columns]]
    b = b[~b.match_id.isin(set(a.match_id))]
    z = pd.concat([a, b], ignore_index=True)
    assert not z.duplicated(key).any(), n
    print(n, len(a), "+", len(b))
    return przed(z)


def main():
    both("matches", ["match_id"]).to_parquet(E / "matches.parquet")
    both("player_match", ["match_id", "player_id"]).to_parquet(E / "player_match.parquet")
    s = both("shots", ["match_id", "shot_id"])
    o = (s.result == "Goal") & (s.x < 40)
    s.loc[o, "result"] = "OwnGoal"
    s.to_parquet(E / "shots.parquet")
    print(
        "gole samobojcze oznaczone osobno:", int(o.sum())
    )  # zrodlo zapisuje je jak zwykly gol strzelca, z pozycja pod wlasna bramka
    m = pd.read_parquet(P / "cups_matches.parquet")
    m = przed(m[m.competition_id.isin(EUR)])
    x = (
        pd.read_parquet(P / "cups_player_match.parquet")
        .drop(columns=["competition_id", "season"])
        .merge(m[["match_id", "competition_id", "season", "date"]], on="match_id")
    )
    x = x[x.minutes > 0]
    x["date"] = pd.to_datetime(x.date)
    x.to_parquet(E / "cups_pm.parquet")
    m.to_parquet(E / "cups_matches.parquet")
    print("puchary", len(m), "mecze", len(x), "wystepy", x.player_id.nunique(), "graczy")


if __name__ == "__main__":
    main()
