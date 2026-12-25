"""Zdania skauta zamieniane na filtry. Dziala na danych demo i na prawdziwych."""

import json, pytest, numpy as np
from fastapi.testclient import TestClient
from scout.server import app, P, DT, BY
from scout.search import parse, find
from scout.fields import F, label

c = TestClient(app, raise_server_exceptions=False)
IX = DT.ix


def ps(q):
    return parse(q, DT)


def K(q):
    return {x["f"] + (":p" if x.get("m") == "p" else ""): x for x in ps(q)["conds"]}


def hits(q):
    r = ps(q)
    return [P[i] for i in np.where(find(DT, r["conds"], r["similar"])["ok"])[0]]


# (zdanie, oczekiwane warunki: pole -> czesc warunku)
CASES = [
    (
        "napastnik nie starszy niż 25 lat i nie droższy niż 1 mln",
        {"age": {"hi": 25}, "value": {"hi": 1000000.0}},
    ),
    ("pomocnik, który nie jest z Ekstraklasy", {"lig": {"in": [196], "no": True}}),
    (
        "stoper z ligi czeskiej lub austriackiej do 800k",
        {"lig": {"in": [122, 38]}, "value": {"hi": 800000.0}, "pos": {"in": ["SO"]}},
    ),
    (
        "napastnik 20-23 lata, wartość 500 tys. - 2 mln",
        {"age": {"lo": 20, "hi": 23}, "value": {"lo": 500000.0, "hi": 2000000.0}},
    ),
    (
        "defensywny pomocnik min. 2,5 odbioru na mecz i 85% celnych podań",
        {"tack": {"lo": 2.5}, "passp": {"lo": 0.85}},
    ),
    ("szóstka która nie traci piłek", {"lost:p": {"lo": 75}}),
    ("napastnik który strzela więcej niż wynika z xG", {"over": {"lo": 1}}),
    (
        "skrzydłowy który dużo drybluje i ma skuteczność powyżej 50%",
        {"drib:p": {"lo": 75}, "dribp": {"lo": 0.5}},
    ),
    (
        "młody Polak grający za granicą do 23 lat",
        {"age": {"hi": 23}, "nat": {"in": ["Poland"]}, "lig": {"in": [196], "no": True}},
    ),
    ("obrońca który może grać na lewej i na środku", {"pos": {"in": ["LO", "SO"], "all": True}}),
    (
        "stoper powyżej 190 cm wygrywający ponad 65% pojedynków w powietrzu",
        {"height": {"lo": 190}, "airp": {"lo": 0.65}},
    ),
    ("napastnik, który nie strzela karnych", {"pk": {"hi": 0}}),
    (
        "napastnicy z kontraktem do czerwca 2027 w Ekstraklasie",
        {"contract": {"hi": 202706}, "lig": {"in": [196]}},
    ),
    (
        "lewy obronca do 1mln, 80 percentyl w odbiorach",
        {"tack:p": {"lo": 80}, "value": {"hi": 1000000.0}},
    ),
    ("boczny obrońca, top 5% przechwytów", {"inter:p": {"lo": 95}}),
    (
        "gracz z co najmniej 1500 minut, poniżej 22 lat, poziom powyżej 80",
        {"mins": {"lo": 1500}, "lvl": {"lo": 80}, "age": {"hi": 22, "strict": True}},
    ),
    ("ósemka która wchodzi w pole karne i ma min 5 goli", {"box:p": {"lo": 75}, "g12": {"lo": 5}}),
    ("wysoki napastnik, min 8 goli w tym sezonie", {"gs": {"lo": 8}, "height": {"lo": 188}}),
    ("stoper spoza Unii Europejskiej do 24 lat", {"eu": {"no": True}}),
    ("skrzydłowy odwrócony", {"inv": {}}),
    ("piłkarz bez kontuzji, regularnie gra", {"injm": {"hi": 2}, "share": {"lo": 0.6}}),
    ("napastnik 30+ meczów", {"mins": {"lo": 2100}}),
    ("napastnik z Danii do 24 lat", {"kraj": {"in": ["Denmark"]}}),
    (
        "striker under 23 with 10 goals",
        {"g12": {"lo": 10}, "pos": {"in": ["N"]}, "age": {"hi": 23}},
    ),
    ("skrzydłowy wart od 1 do 3 mln", {"value": {"lo": 1000000.0, "hi": 3000000.0}}),
    ("bramkarz do 25 lat który dobrze gra nogami", {"passp:p": {"lo": 75}}),
]


@pytest.mark.parametrize("q,exp", CASES)
def test_warunki(q, exp):
    k = K(q)
    assert not ps(q)["words"], ps(q)["words"]
    for f, want in exp.items():
        assert f in k, (f, list(k))
        for a, b in want.items():
            assert sorted(k[f][a]) == sorted(b) if isinstance(b, list) else k[f][a] == b, (
                f,
                a,
                k[f],
            )


def test_brak_danych_jest_nazwany():
    r = ps("szybki lewy obrońca z charakterem")
    assert (
        len(r["nope"]) == 1
        and not r["words"]
        and any(c["f"] == "speed" for c in r["conds"])
        and any("2025/26" in n for n in r["notes"])
    )
    assert len(ps("stoper z niską pensją i mocnym charakterem")["nope"]) == 2
    assert ps("stoper z ligi słoweńskiej")["notes"]


def test_literowki():
    r = ps("napasnik do 24 lat z alsvenskan")
    assert len(r["fixed"]) == 2 and {x["f"] for x in r["conds"]} == {"pos", "age", "lig"}


def test_nieznane_nazwisko_nie_zwraca_wszystkich():
    assert c.get("/api/search", params=dict(q="Xyzkowski")).json()["total"] == 0


def test_lub_miedzy_statystykami():
    q = "skrzydłowy z min 0.3 xA lub 0.3 xG"
    a = len(hits(q))
    assert a > len(hits("skrzydłowy z min 0.3 xA")) and a > len(hits("skrzydłowy z min 0.3 xG"))


post = lambda **k: c.post("/api/find", json=k)


def test_licznik_bez_warunku():
    C = [dict(f="pos", **{"in": ["N"]}), dict(f="age", hi=22), dict(f="g12", lo=8)]
    d = post(conds=C).json()
    for i, x in enumerate(d["conds"]):
        assert x["bez"] == post(conds=C[:i] + C[i + 1 :]).json()["total"] >= d["total"]


def test_mile_widziane_nie_zawęza():
    C = [dict(f="pos", **{"in": ["LS", "PS"]}), dict(f="age", hi=23)]
    a = post(conds=C, limit=20).json()
    b = post(conds=C + [dict(f="drib", m="p", lo=85, nice=True)], limit=20).json()
    assert a["total"] == b["total"]
    q = lambda d: np.nanmean([DT.Q["drib"][IX[x["id"]]] for x in d["rows"]])
    assert q(b) > q(a)


def test_bledne_warunki():
    assert (
        post(conds=[dict(f="nic")]).status_code == 400
        and post(conds=[dict(f="age", hi="x")]).status_code == 400
        and post(conds=[dict(f="age")]).json()["total"] == len(P)
    )


def test_najblizsi_maja_powod():
    assert all(
        x["cond"] and x["val"]
        for x in post(
            conds=[dict(f="pos", **{"in": ["N"]}), dict(f="age", hi=19), dict(f="g12", lo=14)]
        ).json()["near"]
    )


def test_percentyl_wobec_szukanej_pozycji():
    """boczny obronca szukany na skrzydlo jest porownany ze skrzydlowymi"""
    d = post(
        conds=[dict(f="pos", **{"in": ["LS", "PS"]}), dict(f="drib", m="p", lo=75)],
        cols=["drib"],
        limit=1500,
    ).json()
    fb = [x for x in d["rows"] if x["g"] == "FB"]
    for x in fb:
        i = IX[x["id"]]
        r = DT.V["drib"][(DT.g == "AM") & (DT.lig == DT.lig[i]) & (DT.mins >= 450)]
        assert DT.V["drib"][i] >= np.nanquantile(r, 0.7)


def test_losowe_zdania_nie_wywracaja_parsera():
    import random

    R = random.Random(7)
    A = [
        "lewonożny",
        "prawonożny",
        "młody",
        "tani",
        "wysoki",
        "bramkostrzelny",
        "ofensywny",
        "defensywny",
        "doświadczony",
    ]
    B = [
        "stoper",
        "skrzydłowy",
        "lewy obrońca",
        "szóstka",
        "napastnik",
        "bramkarz",
        "pomocnik",
        "prawy wahadłowy",
        "piłkarz",
    ]
    C_ = [
        "0,5 gola na mecz",
        "min 0,3 xA",
        "85% celnych podań",
        "2+ przechwyty",
        "10 goli w sezonie",
        "5 asyst w tym sezonie",
        "do 23 lat",
        "od 20 do 24 lat",
        "do 1,5 mln",
        "500 tys. - 2 mln",
        "poniżej 800k",
        "190 cm+",
        "60 percentyl w odbiorach",
        "top 10% dryblingów",
        "1500 minut",
        "nie z Ekstraklasy",
        "z Danii",
        "z ligi czeskiej",
        "z kontraktem do 2027",
        "bez kontuzji",
        "nie traci piłek",
        "mocny w powietrzu",
        "na prawej stronie",
        "3 gole głową",
        "w formie",
        "spoza UE",
        "0,2 xG lub 0,2 xA",
        "40% pojedynków",
        "rzadko fauluje",
    ]
    for _ in range(1200):
        q = " ".join(
            [
                R.choice(A) if R.random() < 0.5 else "",
                R.choice(B),
                *[R.choice([", ", " i ", " ", "; "]) + x for x in R.sample(C_, R.randint(1, 5))],
            ]
        )
        r = ps(q)
        assert r["conds"] and not r["words"], (q, r["words"])
        for x in r["conds"]:
            assert x["label"] and (
                x.get("lo") is None
                or x.get("hi") is None
                or x["lo"] <= x["hi"]
                or x["f"] == "contract"
            ), (q, x)


def test_noga_to_nie_strona():
    k = K("lewonożny skrzydłowy grający na prawej stronie do 2 mln")
    assert k["pos"]["in"] == ["PS"] and k["foot"]["in"] == ["left"] and k["value"]["hi"] == 2e6


@pytest.mark.parametrize(
    "q,f,lo",
    [
        ("gracz z min 0,5 gola na mecz", "goals", 0.5),
        ("napastnik z minimum 15 golami i asystami łącznie", "ga12", 15),
        ("stoper 185 cm+", "height", 185),
    ],
)
def test_drobiazgi(q, f, lo):
    assert K(q)[f]["lo"] == lo


@pytest.mark.parametrize(
    "q,l",
    [
        ("napastnik z premier league do 23 lat", 47),
        ("stoper z la liga", 87),
        ("skrzydłowy z serie a", 55),
        ("pomocnik z ligue 1", 53),
        ("bramkarz z bundesligi", 54),
        ("napastnik z 2. bundesligi", 146),
        ("stoper z la liga 2", 140),
        ("obrońca z serie b", 86),
    ],
)
def test_mocne_ligi(q, l):
    r = ps(q)
    assert K(q)["lig"]["in"] == [l] and not r["words"], r


def test_puchary():
    k = K("pomocnik do 25 lat, gra w europejskich pucharach")
    assert k["cupm"]["lo"] == 180 and k["age"]["hi"] == 25 and k["pos"]


def test_dwa_limity_obok_siebie():
    k = K("bramkarz do 27 lat do 700 tys dobrze gra nogami")
    assert (
        k["age"] == {**k["age"], "hi": 27}
        and "lo" not in k["age"]
        and k["value"]["hi"] == 7e5
        and k["pos"]["in"] == ["BR"]
    )
    k = K("napastnik do 1 mln do 23 lat")
    assert k["value"]["hi"] == 1e6 and k["age"]["hi"] == 23
    k = K("stoper od 20 do 24 lat")
    assert k["age"]["lo"] == 20 and k["age"]["hi"] == 24
    k = K("skrzydłowy 500 tys do 2 mln")
    assert k["value"]["lo"] == 5e5 and k["value"]["hi"] == 2e6


def test_defensywny_pomocnik_w_kazdej_kolejnosci():
    assert (
        K("pomocnik defensywny do 25 lat")["pos"]["in"]
        == K("defensywny pomocnik do 25 lat")["pos"]["in"]
    )


def test_szybkosc():
    assert K("skrzydłowy powyżej 34 km/h")["speed"]["lo"] == 34 and any(
        c["f"] == "speed" and c["m"] == "p" for c in ps("szybki skrzydłowy")["conds"]
    )


def test_zasieg_w_zdaniu():
    assert K("stoper w zasięgu Ekstraklasy")["zas"]["lo"] == 20


def test_zasieg_nie_podbija_dopasowania():
    from fastapi.testclient import TestClient
    from scout.server import app, BY

    r = TestClient(app).post("/api/find", json=dict(conds=[dict(f="zas", lo=20)], limit=40)).json()
    assert (
        r["conds"][0]["label"] == "w zasięgu Ekstraklasy"
        and all(BY[x["id"]]["zas"] >= 20 for x in r["rows"])
        and sum(BY[x["id"]]["zas"] for x in r["rows"]) / 40 < 95
    )
