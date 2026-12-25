"""Zegar projektu (engine/czas.py): data i sezon maja wynikac z danych, a nie z kodu."""

import json, os, re, subprocess, sys, pathlib, pytest, pandas as pd
from engine import czas as CZ

R = pathlib.Path(__file__).resolve().parents[1]


def dnia(d):
    k = "import json;from engine import czas as c;print(json.dumps(dict(now=str(c.NOW.date()),y=c.Y,yc=c.YC,sez=c.SEZ,cut=c.CUT,pelne=str(c.PELNE.date()),snap=c.SNAP,kon=c.KONS,konm=c.KONM)))"
    return json.loads(
        subprocess.run(
            [sys.executable, "-c", k],
            cwd=R,
            env={**os.environ, "SCOUT_DATE": d},
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )


def test_data_to_dzien_po_ostatnim_meczu():
    m = pd.read_parquet(CZ._D / "engine/matches.parquet", columns=["date"])
    c = pd.read_parquet(CZ._D / "engine/cups_matches.parquet", columns=["date"])
    o = max(m.date.astype(str).max()[:10], c.date.astype(str).max()[:10])
    n = (CZ.NOW - pd.Timestamp(o)).days
    assert n == 1 if not os.environ.get("SCOUT_DATE") else n >= 1


@pytest.mark.parametrize(
    "d,sez,kon,cut,pelne",
    [
        ("2025-12-24", "2025/2026", "2026-06-30", "2025-07-01", "2025-01-01"),
        ("2026-05-20", "2025/2026", "2026-06-30", "2025-07-01", "2025-01-01"),
        ("2026-07-03", "2025/2026", "2027-06-30", "2026-01-01", "2025-07-01"),
        ("2026-08-20", "2026/2027", "2027-06-30", "2026-01-01", "2025-07-01"),
        ("2026-12-24", "2026/2027", "2027-06-30", "2026-07-01", "2026-01-01"),
        ("2027-02-10", "2026/2027", "2027-06-30", "2026-07-01", "2026-01-01"),
        ("2027-06-15", "2026/2027", "2027-06-30", "2027-01-01", "2026-01-01"),
    ],
)
def test_sezon_i_okna(d, sez, kon, cut, pelne):
    z = dnia(d)
    assert (
        (z["now"], z["sez"], z["kon"]) == (d, sez, kon)
        and z["cut"][-1][0] == cut
        and z["pelne"] == pelne
        and z["snap"][-1] == d
    )
    # nauka zawsze konczy sie co najmniej rok przed testem, a test ma co najmniej 150 dni wyniku
    assert len(z["cut"]) == 3
    for te, tr in z["cut"]:
        assert (pd.Timestamp(te) - pd.Timestamp(tr)).days >= 365 and (
            pd.Timestamp(d) - pd.Timestamp(te)
        ).days >= 150
    assert (pd.Timestamp(d) - pd.Timestamp(z["pelne"])).days >= 350 and z["snap"] == sorted(
        set(z["snap"])
    )


STALE = re.compile(
    r"""((?:sezonu|sezonie|Ekstraklasy) 2025/26|2021/22–2025/26|2020/21-2024/25)"""
)  # zbiory, ktore naprawde sa z jednego okresu


def test_bez_dat_na_sztywno():
    """biezacy sezon, dzisiejsza data i koniec kontraktow nie moga wrocic do kodu"""
    zle = []
    for f in [
        *sorted((R / "engine").glob("*.py")),
        *(
            R / "scout" / n
            for n in ("common.py", "server.py", "advice.py", "search.py", "fields.py")
        ),
        *sorted((R / "scout/web").glob("*.js")),
    ]:
        for i, l in enumerate(open(f), 1):
            t = STALE.sub("", l)
            if f.suffix == ".py":
                t = re.sub(r"(^|\s)#.*", "", t)
            for m in re.finditer(
                r"202[5-9][-/]\d\d|2026/2027|2025/2026|['\"]202[5-9]['\"]|==202[5-9]\b|(?:czerwca|grudzień|grudnia|jesień|lipca) 202[5-9]|\b202[67](?:0[1-9]|1[0-2])\b",
                t,
            ):
                zle.append(f"{f.name}:{i} {m[0]}")
    assert not zle, zle


def test_panel_i_silnik_maja_te_sama_date():
    from scout.server import app
    from fastapi.testclient import TestClient

    r = TestClient(app).get("/api/players").json()
    s = json.load(open(CZ.STAN))
    assert (
        r["generated"] == r["stan"]["data"] == s["data"] == str(CZ.NOW.date())
        and r["stan"]["sez"] == CZ.SEZ
    )
