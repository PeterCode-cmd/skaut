"""Bezpieczne odswiezenie panelu:  .venv/bin/python -m engine.odswiez
Liczy silnik w osobnym folderze, puszcza testy i porownuje jakosc z obecna wersja. Podmienia data/engine dopiero, gdy wszystko jest w porzadku; poprzednia wersja zostaje w data/engine_poprzedni.
  --wymus    licz nawet, gdy dane wejsciowe sie nie zmienily
  --cofnij   wroc do poprzedniej wersji (drugie --cofnij przywraca nowsza)
Po podmianie trzeba uruchomic serwer ponownie. Notatek (data/notes.json) to nie dotyka.
Kod wyjscia: 0 = podmienione albo nic nowego, 1 = odrzucone, panel zostaje na starej wersji, 2 = inne odswiezanie juz trwa.
"""

import hashlib, json, os, pathlib, shutil, subprocess, sys, time

R = pathlib.Path(__file__).resolve().parents[1]
D = R / "data"
E = D / "engine"
STARY = D / "engine_poprzedni"
W = R / ".odswiezanie"
BLOK = R / ".odswiezanie.blok"
J = lambda p: json.load(open(p))


def odcisk():
    """zmienia sie, gdy zmieni sie ktorykolwiek plik wejsciowy albo kod silnika"""
    h = hashlib.sha256()
    P = [
        *(D / "processed").glob("*.parquet"),
        *(D / "raw").glob("*"),
        *D.glob("*.csv"),
        D / "tm.duckdb",
        *(D / "raw_scrape").glob("*/*"),
    ]
    for p in sorted(P):
        if p.exists():
            s = p.stat()
            h.update(f"{p.relative_to(D)}|{s.st_size}|{int(s.st_mtime)}".encode())
    for p in sorted((R / "engine").glob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()


def miary(e):
    """liczby, po ktorych poznajemy, ze cos sie zepsulo"""
    P = J(e / "app/players.json")
    ek = [p for p in P if p["ek"]]
    m = J(e / "minutes_report.json")["minuty"]["do Ekstraklasy"]
    f = J(e / "market_report.json")["fair"]
    r = J(e / "reach_report.json")
    return dict(
        data=J(e / "app/stan.json")["data"],
        gracze=len(P),
        ekstraklasa=len(ek),
        kluby=len({p["team"] for p in ek}),
        z_wartoscia=sum(p["value"] is not None for p in P) / len(P),
        z_ocena=sum(p["lvl"] is not None for p in ek),
        auc_minuty=sum(v["auc"] for v in m.values() if isinstance(v, dict) and "auc" in v)
        / max(sum(isinstance(v, dict) and "auc" in v for v in m.values()), 1),
        r2_wartosc=f["r2"],
        auc_zasieg=r["wszyscy"]["pelny"],
        badania=len(J(e / "app/facts.json")["facts"]),
    )


def bramka(a, b):
    """powody odrzucenia nowej wersji b wzgledem obecnej a (a moze byc None przy pierwszym uruchomieniu)"""
    z = []
    if b["kluby"] != 18:
        z.append(f"klubow Ekstraklasy jest {b['kluby']}, a powinno byc 18")
    if not 430 <= b["ekstraklasa"] <= 680:
        z.append(f"graczy Ekstraklasy: {b['ekstraklasa']}")
    if b["z_wartoscia"] < 0.9:
        z.append(f"wycene ma tylko {b['z_wartoscia']:.0%} graczy")
    if a:
        if b["data"] < a["data"]:
            z.append(f"nowe dane sa starsze ({b['data']}) niz obecne ({a['data']})")
        if b["gracze"] < 0.85 * a["gracze"]:
            z.append(f"graczy ubylo z {a['gracze']} do {b['gracze']}")
        for k, n, d in (
            ("auc_minuty", "prognoza minut", 0.04),
            ("r2_wartosc", "wartosc z gry", 0.04),
            ("auc_zasieg", "zasieg Ekstraklasy", 0.04),
        ):
            if b[k] < a[k] - d:
                z.append(f"{n} jest wyraznie gorsza: {a[k]:.3f} -> {b[k]:.3f}")
        if b["badania"] < a["badania"] - 6:
            z.append(f"zniknela czesc badan: {a['badania']} -> {b['badania']}")
    return z


def historia(e):
    """dzisiejsze wyceny i prognozy, zeby za pol roku i rok sprawdzic, czy sie sprawdzily"""
    import pandas as pd

    P = J(e / "app/players.json")
    k = [
        "id",
        "team",
        "lig",
        "ek",
        "age",
        "mins",
        "value",
        "fair",
        "gap",
        "lvl",
        "own",
        "mk",
        "form",
        "up",
        "out",
        "ppl",
        "zas",
    ]
    x = pd.DataFrame(
        [
            {**{c: p.get(c) for c in k}, **{f"q{i}": v for i, v in enumerate(p.get("q") or [])}}
            for p in P
        ]
    )
    r = J(e / "app/reach.json") if (e / "app/reach.json").is_file() else {}
    x["zas"] = [r.get(str(i)) if not isinstance(r.get(str(i)), dict) else None for i in x.id]
    d = J(e / "app/stan.json")["data"]
    (D / "historia").mkdir(exist_ok=True)
    f = D / f"historia/{d}.parquet"
    x.to_parquet(f)
    return f


def przygotuj():
    shutil.rmtree(W, ignore_errors=True)
    (W / "data/engine/app").mkdir(parents=True)
    for n in ("engine", "scout", "tests", "tests_dane"):
        if (R / n).is_dir():
            shutil.copytree(R / n, W / n, ignore=shutil.ignore_patterns("__pycache__"))
    for p in D.iterdir():
        if p.name in ("engine", "engine_poprzedni", "historia") or p.name.startswith("."):
            continue
        if p.name == "notes.json":
            shutil.copy2(p, W / "data/notes.json")  # testy nie moga dotknac prawdziwych notatek
        else:
            (W / "data" / p.name).symlink_to(p.resolve())


def zamien(a, b, c):
    """a -> b, b -> c; przy bledzie wraca do stanu sprzed"""
    if c.exists():
        shutil.rmtree(c)
    if b.exists():
        b.rename(c)
    try:
        a.rename(b)
    except Exception:
        if c.exists():
            c.rename(b)
        raise


def main(arg):
    if "--cofnij" in arg:
        if not STARY.exists():
            print("Nie ma poprzedniej wersji.")
            return 1
        t = D / ".engine_tmp"
        shutil.rmtree(t, ignore_errors=True)
        E.rename(t)
        STARY.rename(E)
        t.rename(STARY)
        print("Wrocila wersja z danymi do", J(E / "app/stan.json")["data"])
        return 0
    if BLOK.exists():
        try:
            os.kill(int(BLOK.read_text()), 0)
            print("Inne odswiezanie juz trwa.")
            return 2
        except (ValueError, ProcessLookupError):
            pass
    BLOK.write_text(str(os.getpid()))
    try:
        o = odcisk()
        f = E / "odcisk.txt"
        if f.is_file() and f.read_text() == o and "--wymus" not in arg:
            print("Dane sie nie zmienily, nic do liczenia.")
            return 0
        przygotuj()
        env = {k: v for k, v in os.environ.items() if k not in ("SCOUT_DATE", "SCOUT_DATA")}
        t = time.time()
        log = open(R / ".odswiezanie.log", "w")
        for n, k in (
            ("silnik", ["-m", "engine.pipeline"]),
            (
                "testy",
                ["-m", "pytest", "-q", *[t for t in ("tests", "tests_dane") if (W / t).is_dir()]],
            ),
        ):
            print(n, "...", flush=True)
            r = subprocess.run(
                [sys.executable, *k], cwd=W, env=env, stdout=log, stderr=subprocess.STDOUT
            )
            if r.returncode:
                print(f'ODRZUCONE: {n}, kod {r.returncode}. Szczegoly: {R/".odswiezanie.log"}')
                return 1
        n = W / "data/engine"
        a = miary(E) if (E / "app/players.json").is_file() else None
        b = miary(n)
        z = bramka(a, b)
        print("bylo", a)
        print("jest", b)
        if z:
            print("ODRZUCONE:", *z, sep="\n  - ")
            return 1
        u = J(n / "kadry_report.json")["uwaga"]
        if u:
            print("UWAGA: lista kadr wyglada na nieaktualna dla", u)
        for p in E.rglob(
            "*.bak"
        ):  # cudze kopie zapasowe przechodza dalej, zeby kolejna podmiana ich nie skasowala
            q = n / p.relative_to(E)
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, q)
        (n / "odcisk.txt").write_text(o)
        zamien(n, E, STARY)
        print("zapis prognoz", historia(E).name)
        print(
            f'GOTOWE w {(time.time()-t)/60:.1f} min, dane do {b["data"]}. Uruchom serwer ponownie.'
        )
        return 0
    finally:
        BLOK.unlink(missing_ok=True)
        shutil.rmtree(W, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
