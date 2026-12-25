"""Laczenie graczy FotMob z Transfermarkt przez otwarta liste osob (reep_people.csv): ta sama data urodzenia i te same slowa w nazwisku."""

import json, re, unicodedata
import pandas as pd
from .czas import _D


def klucz(s):
    s = unicodedata.normalize("NFKD", str(s))
    s = (
        "".join(c for c in s if not unicodedata.combining(c))
        .replace("ł", "l")
        .replace("Ł", "L")
        .lower()
    )
    return tuple(sorted(re.sub(r"[^a-z0-9]+", " ", s).split()))


def mapowanie():
    """player_id, tm_id dla graczy z panelu; niejednoznaczne pomijamy. Wymaga app/players.json, wiec tylko po kroku export"""
    ids = [int(p["id"]) for p in json.load(open(_D / "engine/app/players.json"))]
    p = pd.read_parquet(
        _D / "processed/players.parquet", columns=["player_id", "name", "birth_date"]
    )
    p = p[p.player_id.isin(set(ids))]
    M = {}
    f = _D / "probe/reep_people.csv"
    if f.is_file():
        r = pd.read_csv(
            f, usecols=["key_transfermarkt", "name", "full_name", "date_of_birth"], low_memory=False
        )
        r["tm"] = pd.to_numeric(r.key_transfermarkt, errors="coerce")
        r = r[r.tm.notna()]
        K = {}
        for a, b, d, t in zip(r["name"], r.full_name, r.date_of_birth.astype(str).str[:10], r.tm):
            for n in (a, b):
                if isinstance(n, str) and n:
                    K.setdefault((d, klucz(n)), set()).add(int(t))
        for i, n, d in zip(p.player_id, p["name"], p.birth_date):
            c = K.get((str(d)[:10], klucz(n)), ()) if isinstance(d, str) else ()
            if len(c) == 1:
                M[int(i)] = next(iter(c))
    m = pd.read_parquet(_D / "processed/id_map.parquet")
    m = m[m.tm_id.notna()]
    for i, t in zip(m.player_id, m.tm_id):
        M.setdefault(int(i), int(t))
    return pd.DataFrame([(i, M[i]) for i in ids if i in M], columns=["player_id", "tm_id"])
