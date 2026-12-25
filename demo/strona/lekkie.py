"""Modele przepisane na sam NumPy, zeby przegladarka nie musiala pobierac scikit-learn. Wyniki sa takie same (tests/test_strona.py)."""

import numpy as np


class Liniowy:
    """imputacja mediana, standaryzacja i model liniowy albo logistyczny"""

    def __init__(self, rura):
        k = {type(s).__name__: s for _, s in rura.steps}
        imp = k.get("SimpleImputer")
        sk = k["StandardScaler"]
        m = rura.steps[-1][1]
        self.brak = None if imp is None else np.array(imp.statistics_, float)
        assert self.brak is None or not np.isnan(self.brak).any()
        self.sr, self.sd = np.array(sk.mean_, float), np.array(sk.scale_, float)
        self.coef_ = np.atleast_2d(np.array(m.coef_, float))
        self.wolny = float(np.ravel(m.intercept_)[0])

    def transform(self, X):
        x = np.array(X, dtype=float)
        if self.brak is not None:
            x = np.where(np.isnan(x), self.brak, x)
        return (x - self.sr) / self.sd

    def predict(self, X):
        return self.transform(X) @ self.coef_[0] + self.wolny

    def predict_proba(self, X):
        p = 1 / (1 + np.exp(-self.predict(X)))
        return np.column_stack([1 - p, p])

    def __getitem__(self, _):  # serwer pyta o rura[:-1].transform i rura[-1].coef_
        return self


class Drzewa:
    """HistGradientBoostingClassifier: suma drzew, brak danych idzie tam, gdzie w nauce"""

    def __init__(self, m):
        self.start = float(np.ravel(m._baseline_prediction)[0])
        self.d = []
        for (p,) in m._predictors:
            n = p.nodes
            self.d.append(
                {
                    k: np.array(n[k], t)
                    for k, t in (
                        ("value", "f8"),
                        ("feature_idx", "i4"),
                        ("num_threshold", "f8"),
                        ("missing_go_to_left", "?"),
                        ("left", "i4"),
                        ("right", "i4"),
                        ("is_leaf", "?"),
                    )
                }
            )

    def predict_proba(self, X):
        x = np.array(X, dtype=float)
        r = np.arange(len(x))
        s = np.full(len(x), self.start)
        for d in self.d:
            w = np.zeros(len(x), int)
            while True:
                idzie = ~d["is_leaf"][w]
                if not idzie.any():
                    break
                v = x[r, d["feature_idx"][w]]
                lewo = np.where(np.isnan(v), d["missing_go_to_left"][w], v <= d["num_threshold"][w])
                w = np.where(idzie, np.where(lewo, d["left"][w], d["right"][w]), w)
            s += d["value"][w]
        p = 1 / (1 + np.exp(-s))
        return np.column_stack([1 - p, p])


def lekki(m):
    return Liniowy(m) if type(m).__name__ == "Pipeline" else Drzewa(m)
