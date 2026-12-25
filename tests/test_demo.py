"""Wymyslona liga (demo/): dziala na niej caly silnik i panel, a w danych nie ma prawdziwych klubow ani graczy.
Uruchomienie:  python -m demo --bez-panelu && SCOUT_DATA=demo/data python -m pytest -q tests"""

import json, re, pytest, pandas as pd
from engine.base import D, E, P, DEMO, LEAGUE

pytestmark = pytest.mark.skipif(not DEMO, reason="tylko na danych demo")


@pytest.fixture(scope="module")
def g():
    from fastapi.testclient import TestClient
    from scout.server import app

    c = TestClient(app)
    return lambda u, **k: c.get(u, params=k)


@pytest.fixture(scope="module")
def ek(g):
    return g("/api/players").json()["players"]


def test_panel_oznacza_demo(g):
    j = g("/api/players").json()
    assert (
        j["stan"]["demo"] is True
        and len({p["club"] for p in j["players"]}) == 18
        and 430 < len(j["players"]) < 600
    )


def test_kazda_strona_dziala(g, ek):
    for p in ek[::25]:
        assert g(f"/api/players/{p['id']}").status_code == 200
    for t in {p["team"] for p in ek}:
        assert (
            g(f"/api/club/{t}").status_code == 200 and g(f"/api/targets/{t}", g="CB").json()["rows"]
        )
    for u in ("facts", "abroad", "leagues", "research", "clubs"):
        assert g(f"/api/{u}").status_code == 200


def test_szukanie_zdaniem(g):
    r = g("/api/search", q="lewonożny stoper do 25 lat").json()
    assert r["total"] > 0


def test_bez_prawdziwych_nazw():
    t = " ".join(p.read_text() for p in (E / "app").glob("*.json"))
    zle = re.findall(
        r"Legia|Lech Pozna|Raków|Jagiellonia|Widzew|Cracovia|Bundesliga|Eredivisie|Premier League|LaLiga|Lewandowski|Serie A",
        t,
    )
    assert not zle, set(zle)


def test_silnik_odkrywa_ukryty_poziom_lig():
    """symulacja zna prawdziwy poziom kazdej ligi, silnik nie: ma go odtworzyc z meczow, wycen i transferow"""
    from demo.generuj import LIGI

    L = pd.read_parquet(E / "leagues.parquet").set_index("id").L
    p = pd.Series({k: v[1] for k, v in LIGI.items()})
    assert p.corr(L.reindex(p.index), method="spearman") > 0.85


def test_wyniki_zgadzaja_sie_ze_strzalami():
    m = pd.read_parquet(P / "matches.parquet")
    m = m[m.has_player_stats]
    s = pd.read_parquet(P / "shots.parquet")
    s = s[(s.result == "Goal") & s.match_id.isin(m.match_id)]
    assert (
        len(s) == int((m.home_score + m.away_score).sum())
        and 2.2 < (m.home_score + m.away_score).mean() < 3.4
    )


def test_podpowiedz_ktos_jak(g):
    j = g("/api/players").json()
    r = g("/api/search", q=f"ktoś jak {j['stan']['wzor']}, ale młodszy").json()
    assert r["total"] > 0
