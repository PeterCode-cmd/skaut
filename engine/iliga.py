"""Krok 10: sezony w I lidze (90minut) dopisywane do historii graczy z panelu. Wynik: data/engine/app/iliga_seasons.json
{id gracza: [[sezon, klub, mecze, minuty, gole]]}"""

from .base import *


def main():
    panel = {p["id"] for p in json.load(open(E / "app/players.json"))}
    m = pd.read_parquet(P / "id_map.parquet")
    m = m[m.id90.notna()].drop_duplicates("id90")
    fm = dict(zip(m.id90.astype(int), m.player_id.astype(int)))
    x = moze(
        P / "iliga_player_match.parquet", "match_id player_id season date team_name minutes goals"
    )
    x = x[(x.minutes > 0) & x.player_id.map(fm).isin(panel)].sort_values(
        ["date", "match_id"], kind="stable"
    )
    out = {}
    for r in (
        x.groupby(["player_id", "season"])
        .agg(
            club=("team_name", "last"),
            ap=("match_id", "nunique"),
            m=("minutes", "sum"),
            g=("goals", "sum"),
        )
        .reset_index()
        .sort_values("season")
        .itertuples()
    ):
        out.setdefault(fm[r.player_id], []).append(
            [r.season, r.club, int(r.ap), int(r.m), int(r.g)]
        )
    json.dump(
        out, open(E / "app/iliga_seasons.json", "w"), ensure_ascii=False, separators=(",", ":")
    )
    print("gracze z sezonami w I lidze", len(out))


if __name__ == "__main__":
    main()
