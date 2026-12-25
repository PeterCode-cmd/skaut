"""Serwer panelu bez serwera: ten sam scout/server.py, ale wolany bezposrednio, takze w przegladarce (Pyodide).
Zamiast FastAPI, scikit-learn i SciPy sa tu namiastki, a tabele i modele pochodza z jednego pliku stan.pkl (demo/strona/buduj.py).
"""

import inspect, json, math, os, pathlib, pickle, re, sys, types, urllib.parse

import numpy as np, pandas as pd

TU = pathlib.Path(__file__).resolve().parent
os.environ["SCOUT_DATA"] = str(TU / "data")
sys.path.insert(0, str(TU))


# ---------- tabele zapisane niezaleznie od wersji pandas ----------
def tabela(d):
    kol = []
    for k in d.columns:
        v = d[k]
        prosta = isinstance(v.dtype, np.dtype) and v.dtype.kind in "fiubMm"
        kol.append((k, v.to_numpy() if prosta else [None if x is pd.NA else x for x in v]))
    return dict(kol=kol, ix=list(d.index), nazwa=d.index.name)


def odtworz(t):
    n = len(t["ix"])
    d = pd.DataFrame(
        {
            k: v if isinstance(v, np.ndarray) else pd.Series(v, dtype=object).to_numpy()
            for k, v in t["kol"]
        },
        index=pd.RangeIndex(n) if t["ix"] == list(range(n)) else pd.Index(t["ix"]),
    )
    d.index.name = t["nazwa"]
    return d


# ---------- namiastki bibliotek ----------
class HTTPException(Exception):
    def __init__(self, status_code, detail=""):
        self.status_code, self.detail = status_code, detail


class Aplikacja:
    def __init__(self, **_):
        self.trasy = []

    def _trasa(self, metoda, wzor):
        def d(f):
            r = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", wzor) + "$")
            self.trasy.append((metoda, r, f))
            return f

        return d

    def get(self, wzor):
        return self._trasa("GET", wzor)

    def post(self, wzor):
        return self._trasa("POST", wzor)

    def middleware(self, *_):
        return lambda f: f

    def add_middleware(self, *_, **__):
        pass

    def mount(self, *_, **__):
        pass


def _modul(nazwa, **k):
    m = types.ModuleType(nazwa)
    m.__dict__.update(k)
    m.__getattr__ = lambda n: (lambda *_, **__: None)
    sys.modules[nazwa] = m


class _Norm:
    cdf = staticmethod(
        lambda x: np.vectorize(lambda v: 0.5 * math.erfc(-v / math.sqrt(2)), otypes=[float])(x)
    )


def zaladuj():
    _modul("fastapi", FastAPI=Aplikacja, HTTPException=HTTPException, Body=lambda *_: None)
    _modul("fastapi.staticfiles")
    _modul("fastapi.middleware")
    _modul("fastapi.middleware.gzip")
    _modul("scipy")
    _modul("scipy.stats", norm=_Norm)
    for n in "ensemble linear_model pipeline preprocessing impute metrics model_selection".split():
        _modul("sklearn." + n)
    _modul("sklearn")
    S = pickle.load(open(TU / "stan.pkl", "rb"))
    czyt = lambda f: odtworz(S[pathlib.Path(f).name])

    def parquet(f, columns=None, filters=None):
        d = czyt(f)
        for k, _, v in filters or []:
            d = d[d[k] == v]
        return d[columns] if columns else d

    stare = pickle.load
    pd.read_parquet = parquet
    pd.read_pickle = czyt

    def wczytaj(f):
        n = pathlib.Path(f.name).name
        if n not in S:
            return stare(f)
        return {
            k: (
                pd.Series(v["w"], index=v["i"])
                if isinstance(v, dict) and set(v) == {"w", "i"}
                else odtworz(v) if isinstance(v, dict) and "kol" in v else v
            )
            for k, v in S[n].items()
        }

    pickle.load = wczytaj
    import scout.server as s

    return s.app


APP = None


def zapytaj(metoda, adres, cialo=None):
    """zwraca (kod, tekst JSON), tak jak zrobilby to serwer"""
    global APP
    APP = APP or zaladuj()
    u = urllib.parse.urlsplit(adres)
    for m, r, f in APP.trasy:
        g = r.match(u.path)
        if m != metoda or not g:
            continue
        q = {**g.groupdict(), **dict(urllib.parse.parse_qsl(u.query, keep_blank_values=True))}
        k = {}
        try:
            for n, p in inspect.signature(f).parameters.items():
                if p.annotation is dict:
                    k[n] = json.loads(cialo or "{}")
                elif n in q:
                    k[n] = p.annotation(q[n])
            w = f(**k)
        except HTTPException as e:
            return e.status_code, json.dumps({"detail": e.detail}, ensure_ascii=False)
        except (ValueError, TypeError) as e:
            return 422, json.dumps({"detail": str(e)}, ensure_ascii=False)
        return 200, json.dumps(
            w, ensure_ascii=False, separators=(",", ":"), default=lambda v: v.item()
        )
    return 404, '{"detail":"Not Found"}'
