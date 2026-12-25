"""Demo bez serwera (demo/strona): silnik z paczki ma odpowiadac tak samo jak serwer, a gotowe pliki maja byc kompletne.
Najpierw:  python -m demo --bez-panelu && python -m demo.strona.buduj"""

import json, math, subprocess, sys, zipfile
from urllib.parse import quote

import pytest
from engine.base import D, DEMO

S = D / "strona"
pytestmark = pytest.mark.skipif(not DEMO or not S.is_dir(), reason="strona demo nie jest zbudowana")


def pytania():
    from scout.server import P, EKC, CLUBS

    z = [
        "lewonożny stoper do 24 lat, dobrze gra piłką, do 3 mln",
        "szóstka, która dużo odbiera i nie traci piłek, nie z Ekstraklasy",
        "napastnik z minimum 10 golami i asystami, do 27 lat",
        "szybki skrzydłowy z charakterem",
    ]
    q = [("GET", "/api/parse?q=" + quote(t), None) for t in z]
    q += [("GET", "/api/search?q=" + quote(t), None) for t in z]
    q.append(
        (
            "POST",
            "/api/find",
            '{"conds":[{"f":"pos","in":["N"]},{"f":"age","hi":23}],"sort":"value","limit":40}',
        )
    )
    q.append(("POST", "/api/find", '{"conds":[{"f":"zas","lo":20}],"limit":30}'))
    q.append(("POST", "/api/find", '{"conds":[{"f":"nic"}]}'))
    gra = [p for p in P if p["ek"] and p["mins"] >= 900 and p["g"] != "GK"]
    for p in gra[::60]:
        q += [("GET", f"/api/move/{p['id']}?league={l}", None) for l in (47, 122, 182)]
        q += [("GET", f"/api/simulate?player={p['id']}&club={c['id']}", None) for c in CLUBS[::40]]
        q.append(("GET", f"/api/suggest/{p['id']}?skip={gra[1]['id']}", None))
    for t in EKC[::5]:
        for r in ("g=ST&plan=dev&deal=free", "g=CB&scope=all&vmax=4&style=pos", "g=GK&scope=ek"):
            q.append(("GET", f"/api/targets/{t}?{r}", None))
    return q + [("GET", "/api/targets/1?g=ST", None), ("GET", "/api/nie-ma", None)]


def rowne(a, b, gdzie=""):
    if isinstance(a, dict) and isinstance(b, dict):
        assert set(a) == set(b), (gdzie, set(a) ^ set(b))
        for k in a:
            rowne(a[k], b[k], f"{gdzie}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b), (gdzie, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            rowne(x, y, f"{gdzie}[{i}]")
    elif isinstance(a, float) or isinstance(b, float):
        assert a is not None and b is not None and math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9), (
            gdzie,
            a,
            b,
        )
    else:
        assert a == b, (gdzie, a, b)


def test_silnik_z_paczki_odpowiada_jak_serwer(tmp_path):
    from fastapi.testclient import TestClient
    from scout.server import app

    c = TestClient(app)
    Q = pytania()
    zipfile.ZipFile(S / "silnik.zip").extractall(tmp_path)
    (tmp_path / "q.json").write_text(json.dumps(Q))
    kod = "import json,silnik;print(json.dumps([silnik.zapytaj(*q) for q in json.load(open('q.json'))]))"
    r = subprocess.run([sys.executable, "-c", kod], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    for (m, u, b), (k, t) in zip(Q, json.loads(r.stdout.splitlines()[-1])):
        s = (
            c.get(u)
            if m == "GET"
            else c.post(u, content=b, headers={"content-type": "application/json"})
        )
        assert k == s.status_code, (u, k, s.status_code, t[:200])
        rowne(json.loads(t), s.json(), u[:60]) if k == 200 else None


def test_gotowe_pliki_sa_kompletne():
    from scout.server import P

    assert all((S / f"api/players_{p['id']}.json").is_file() for p in P)
    spis = json.loads((S / "api/spis.json").read_text())
    assert len(spis) > 4000 and all((S / "api" / n).is_file() for n in spis)
    t = (S / "api/players.json").read_text()
    assert '"photos/clubs/' in t and '"/photos/' not in t


def test_paczka_ma_tylko_demo():
    z = zipfile.ZipFile(S / "silnik.zip")
    assert "data/DEMO" in z.namelist() and not any("notes" in n for n in z.namelist())
