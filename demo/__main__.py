"""Cale demo jednym poleceniem:  python -m demo
Tworzy wymyslona lige (ok. 1,5 min), liczy na niej silnik (ok. 3 min) i uruchamia panel pod http://127.0.0.1:8770.
Drugie uruchomienie startuje od razu; --od-nowa liczy wszystko jeszcze raz."""

import os, pathlib, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[1]
D = R / "demo/data"
env = {**os.environ, "SCOUT_DATA": str(D), "SCOUT_PORT": os.environ.get("SCOUT_PORT", "8770")}
env.pop("SCOUT_DATE", None)


def krok(*k):
    subprocess.run([sys.executable, "-m", *k], cwd=R, env=env, check=True)


if "--od-nowa" in sys.argv or not (D / "engine/app/facts.json").is_file():
    print("1/2 wymyslona liga", flush=True)
    krok("demo.generuj")
    print("2/2 silnik", flush=True)
    subprocess.run(
        [sys.executable, "-m", "engine.pipeline"],
        cwd=R,
        env=env,
        check=True,
        stdout=open(D / "silnik.log", "w"),
    )
if "--bez-panelu" not in sys.argv:
    print(f"Panel: http://127.0.0.1:{env['SCOUT_PORT']}  (Ctrl+C konczy)", flush=True)
    try:
        krok("scout.server")
    except KeyboardInterrupt:
        pass
