"""Demo jako zwykla strona, bez serwera:  python -m demo.strona.buduj   (wynik w demo/data/strona)

Wiekszosc odpowiedzi serwera zapisujemy jako gotowe pliki JSON. Wyszukiwarka, filtry i symulacje licza sie w przegladarce:
Pyodide uruchamia tam ten sam scout/server.py (demo/strona/silnik.py). Dziala tylko na danych demo.
"""

import json, os, pathlib, pickle, re, shutil, sys, zipfile

R = pathlib.Path(__file__).resolve().parents[2]
D = R / "demo/data"
os.environ["SCOUT_DATA"] = str(D)
sys.path.insert(0, str(R))
CEL = D / "strona"
TU = pathlib.Path(__file__).resolve().parent
# zapytanie, ktore strona "Rynek" wysyla zaraz po otwarciu; gdyby sie zmienilo, odpowie silnik w przegladarce
START = TU / "start.json"
ADRES = "https://petercode-cmd.github.io/skaut/"
nazwa = lambda adres: re.sub(r"[^\w.-]+", "_", adres.removeprefix("/api/"), flags=re.A) + ".json"
wzgledne = lambda t: t.replace('"/photos/', '"photos/').replace('"/images/', '"images/')


def odpowiedzi():
    """adresy, o ktore panel pyta przy zwyklym ogladaniu"""
    from scout.server import P, EKC

    yield from (f"/api/{x}" for x in "players fields clubs research facts leagues abroad".split())
    for t in EKC:
        yield f"/api/club/{t}"
    for p in P:
        yield f"/api/players/{p['id']}"
        if p["ek"]:
            yield f"/api/suggest/{p['id']}?skip="


def paczka():
    """kod i dane dla silnika w przegladarce"""
    import pandas as pd
    from engine import czas as C
    from .lekkie import lekki
    from .silnik import tabela

    E = D / "engine"
    S = {}
    for f in ("matches", "teams", "transfers", "arrivals", "leagues"):
        S[f + ".parquet"] = tabela(pd.read_parquet(E / f"{f}.parquet"))
    pm = pd.read_parquet(
        E / "pm.parquet",
        columns=["season", "competition_id", "player_id", "position_id", "minutes"],
    )
    S["pm.parquet"] = tabela(pm[pm.competition_id == -1])  # mapy pozycji sa w gotowych profilach
    sh = pd.read_parquet(E / "shots.parquet")
    S["shots.parquet"] = tabela(sh[sh.season == "-"])  # strzaly tez
    S["cur.pkl"] = tabela(pd.read_pickle(E / "cur.pkl"))
    otw = lambda f: pickle.load(open(E / f, "rb"))
    szereg = lambda v: dict(w=v.to_numpy(), i=list(v.index))
    e = otw("engine.pkl")
    S["engine.pkl"] = dict(lm=szereg(e["lm"]), tm=szereg(e["tm"]), mz=lekki(e["mz"]))
    n = otw("needs.pkl")
    S["needs.pkl"] = {**{k: v for k, v in n.items() if k != "m"}, "m": lekki(n["m"])}
    m = otw("minutes.pkl")
    S["minutes.pkl"] = dict(
        m={k: tuple(lekki(x) for x in v) for k, v in m["m"].items()},
        past=tabela(m["past"]),
        typ=m["typ"],
    )
    puste = {"cases.json", "seasons.json", "values.json", "moves.json"}  # tylko do profili
    with zipfile.ZipFile(CEL / "silnik.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in [*(R / "engine").glob("*.py"), *(R / "scout").glob("*.py")]:
            if f.name in KOD:
                z.write(f, f"{f.parent.name}/{f.name}")
        z.writestr("engine/__init__.py", "")
        z.writestr("scout/__init__.py", "")
        z.write(TU / "silnik.py", "silnik.py")
        z.write(TU / "lekkie.py", "demo/strona/lekkie.py")
        z.writestr("demo/__init__.py", "")
        z.writestr("demo/strona/__init__.py", "")
        z.writestr("stan.pkl", pickle.dumps(S, protocol=5))
        for n in S:
            if (
                n.endswith(".pkl") and n != "cur.pkl"
            ):  # serwer otwiera plik, a zawartosc podaje silnik.py
                z.writestr(f"data/engine/{n}", "")
        z.write(D / "DEMO", "data/DEMO")
        z.write(D / "ligi.json", "data/ligi.json")
        for f in E.glob("*.json"):
            z.write(f, f"data/engine/{f.name}")
        for f in (E / "app").glob("*.json"):
            if f.name in puste:
                z.writestr(f"data/engine/app/{f.name}", "{}")
            else:
                z.write(f, f"data/engine/app/{f.name}")
        for f in (D / "photos/clubs").glob("*.svg"):
            z.writestr(f"data/photos/clubs/{f.name}", "")  # silnik sprawdza tylko, czy herb jest


KOD = """base.py czas.py build.py m_level.py m_market.py m_minutes.py needs.py snapshots.py
common.py server.py search.py fields.py advice.py""".split()


def main():
    from fastapi.testclient import TestClient
    from engine.base import DEMO

    assert DEMO, "strona powstaje tylko z danych demo"
    from scout.server import app

    c = TestClient(app)
    shutil.rmtree(CEL, ignore_errors=True)
    shutil.copytree(R / "scout/web", CEL)
    shutil.copytree(D / "photos", CEL / "photos")
    (CEL / "api").mkdir()
    spis = []

    def zapisz(adres, r):
        assert r.status_code == 200, (adres, r.text[:200])
        (CEL / "api" / nazwa(adres)).write_text(wzgledne(r.text), encoding="utf-8")
        spis.append(nazwa(adres))
        return r.json()

    for a in odpowiedzi():
        j = zapisz(a, c.get(a))
        if a.startswith("/api/players/") and j.get("move"):
            m = f"/api/move/{j['id']}?league={j['dst']}"
            zapisz(m, c.get(m))
        if a.startswith("/api/club/"):
            for g in j["needs"]:
                q = f"/api/targets/{j['id']}?g={g['g']}&vmax={j['cap']:g}&amax=0&role=&scope=abroad&plan=now&deal=all&style="
                zapisz(q, c.get(q))
    if START.is_file():
        b = START.read_text().strip()
        r = c.post("/api/find", content=b, headers={"content-type": "application/json"})
        (CEL / "api/start.json").write_text(wzgledne(r.text), encoding="utf-8")
        (CEL / "api/start_zapytanie.json").write_text(b)
    (CEL / "api/spis.json").write_text(json.dumps(sorted(x for x in spis if "players_" not in x)))
    paczka()
    shutil.copy(TU / "strona.js", CEL)
    shutil.copy(TU / "watek.js", CEL)
    h = (CEL / "index.html").read_text()
    a = '<script type="module" src="app.js">'
    assert h.count(a) == 1
    h = h.replace(a, '<script src="strona.js"></script>' + a)
    opis = "Scouting system for the Polish football league, running fully in your browser on a simulated league."
    meta = (
        f'<meta name="description" content="{opis}"><meta property="og:title" content="Skaut – demo">'
        f'<meta property="og:description" content="{opis}"><meta property="og:image" content="{ADRES}podglad.jpg">'
        '<meta name="twitter:card" content="summary_large_image">'
    )
    assert h.count("</title>") == 1
    h = h.replace("</title>", "</title>" + meta)
    shutil.copy(R / "docs/img/search.jpg", CEL / "podglad.jpg")
    (CEL / "index.html").write_text(h)
    (CEL / ".nojekyll").write_text("")
    w = sum(f.stat().st_size for f in CEL.rglob("*") if f.is_file())
    print(
        f"strona gotowa: {CEL}, plikow {len(spis)}, razem {w / 1e6:.0f} MB, silnik {(CEL / 'silnik.zip').stat().st_size / 1e6:.1f} MB"
    )


if __name__ == "__main__":
    main()
