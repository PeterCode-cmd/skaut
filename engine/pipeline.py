"""Nowy silnik od zera:  .venv/bin/python -m engine.pipeline   (ok. 4 minuty)"""

import time
from . import czas

if __name__ == "__main__":
    print(
        "stan danych", czas.zapisz(), flush=True
    )  # data i sezon z danych, zanim wczytaja sie moduly
import importlib

importlib.reload(czas)
from . import (
    merge,
    extract,
    link365,
    strength,
    rating,
    snapshots,
    m_level,
    topleagues,
    m_market,
    needs,
    build,
    m_minutes,
    m_reach,
    export,
    extras,
    m_fee,
    bio,
    detail,
    iliga,
    abroad,
    style,
    ranking,
    facts,
)

if __name__ == "__main__":
    for m in (
        merge,
        extract,
        link365,
        strength,
        rating,
        snapshots,
        m_level,
        topleagues,
        m_market,
        needs,
        build,
        m_minutes,
        m_reach,
        export,
        extras,
        m_fee,
        bio,
        detail,
        iliga,
        abroad,
        style,
        ranking,
        facts,
    ):
        t = time.time()
        print("==", m.__name__, flush=True)
        m.main()
        print(f"   {time.time()-t:.0f} s", flush=True)
