"""Bezpieczne odswiezanie (engine/odswiez.py): zle wyniki nie moga trafic do panelu, a poprzednia wersja ma dac sie przywrocic."""

import json, types, pytest
from engine import odswiez as O

A = dict(
    data="2026-12-24",
    gracze=11573,
    ekstraklasa=529,
    kluby=18,
    z_wartoscia=0.96,
    z_ocena=322,
    auc_minuty=0.628,
    r2_wartosc=0.81,
    auc_zasieg=0.778,
    badania=23,
)


def test_bramka_przepuszcza_zwykla_zmiane():
    assert (
        O.bramka(
            A,
            {
                **A,
                "data": "2027-02-10",
                "gracze": 11170,
                "ekstraklasa": 518,
                "auc_minuty": 0.61,
                "r2_wartosc": 0.80,
            },
        )
        == []
        and O.bramka(None, A) == []
    )


@pytest.mark.parametrize(
    "zle",
    [
        dict(kluby=17),
        dict(ekstraklasa=300),
        dict(gracze=8000),
        dict(data="2026-12-01"),
        dict(auc_minuty=0.55),
        dict(r2_wartosc=0.70),
        dict(auc_zasieg=0.70),
        dict(z_wartoscia=0.5),
        dict(badania=10),
    ],
)
def test_bramka_odrzuca(zle):
    assert len(O.bramka(A, {**A, **zle})) == 1


@pytest.fixture
def folder(tmp_path, monkeypatch):
    d = tmp_path / "data"
    for n in ("D", "E", "STARY", "W", "BLOK", "R"):
        monkeypatch.setattr(
            O,
            n,
            dict(
                D=d,
                E=d / "engine",
                STARY=d / "engine_poprzedni",
                W=tmp_path / ".w",
                BLOK=tmp_path / ".blok",
                R=tmp_path,
            )[n],
        )
    (d / "engine/app").mkdir(parents=True)
    (tmp_path / "engine").mkdir()
    (d / "engine/app/stan.json").write_text(json.dumps(dict(data="stara")))
    (d / "engine/app/players.json").write_text("[]")
    (d / "notes.json").write_text('{"1":"moja notatka"}')
    return d


def udawaj(m, folder, kod, nowe):
    def run(k, cwd=None, **_):
        if "engine.pipeline" in k:
            (cwd / "data/engine/app/stan.json").write_text(json.dumps(dict(data="nowa")))
            (cwd / "data/engine/kadry_report.json").write_text('{"uwaga":[]}')
            (cwd / "data/notes.json").write_text("zepsute")
        return types.SimpleNamespace(returncode=kod if "pytest" in k else 0)

    m.setattr(O.subprocess, "run", run)
    m.setattr(O, "miary", lambda e: nowe if "stara" not in (e / "app/stan.json").read_text() else A)
    m.setattr(O, "historia", lambda e: e)


stan = lambda d, n="engine": json.loads((d / n / "app/stan.json").read_text())["data"]


def test_podmiana_i_cofniecie(folder, monkeypatch):
    (folder / "engine/app/x.bak").write_text("k")
    udawaj(monkeypatch, folder, 0, A)
    assert (
        O.main([]) == 0
        and (folder / "engine/app/x.bak").read_text() == "k"
        and stan(folder) == "nowa"
        and stan(folder, "engine_poprzedni") == "stara"
        and (folder / "notes.json").read_text() == '{"1":"moja notatka"}'
    )
    assert (
        O.main([]) == 0 and stan(folder, "engine_poprzedni") == "stara"
    )  # nic nowego: nie liczy drugi raz
    assert (
        O.main(["--cofnij"]) == 0
        and stan(folder) == "stara"
        and stan(folder, "engine_poprzedni") == "nowa"
    )
    assert (
        O.main(["--cofnij"]) == 0
        and stan(folder) == "nowa"
        and not O.BLOK.exists()
        and not O.W.exists()
    )


def test_oblane_testy_albo_gorszy_model_nie_wchodza(folder, monkeypatch):
    udawaj(monkeypatch, folder, 1, A)
    assert O.main([]) == 1 and stan(folder) == "stara"
    udawaj(monkeypatch, folder, 0, {**A, "auc_minuty": 0.5})
    assert (
        O.main([]) == 1
        and stan(folder) == "stara"
        and not (folder / "engine_poprzedni").exists()
        and not O.BLOK.exists()
    )


def test_dwa_naraz(folder, monkeypatch):
    import os

    O.BLOK.write_text(str(os.getpid()))
    udawaj(monkeypatch, folder, 0, A)
    assert O.main([]) == 2 and stan(folder) == "stara"
