"""Slownik pol, po ktorych mozna szukac: jedno zrodlo prawdy dla zdan, filtrow, kolumn i eksportu.
Warunek: {f:pole, m:'v' wartosc | 'p' percentyl w lidze na pozycji, lo, hi, in:[...], all, no, nice}
"""

import json, math, numpy as np
from engine.base import E, LEAGUE, G, PL, C_

POS = {
    "BR": "bramkarz",
    "SO": "środkowy obrońca",
    "LO": "lewy obrońca",
    "PO": "prawy obrońca",
    "LW": "lewy wahadłowy",
    "PW": "prawy wahadłowy",
    "DP": "defensywny pomocnik",
    "SP": "środkowy pomocnik",
    "OP": "ofensywny pomocnik",
    "LS": "lewy skrzydłowy",
    "PS": "prawy skrzydłowy",
    "N": "napastnik",
}
FOOT = {"left": "lewonożny", "right": "prawonożny", "both": "obunożny"}
ALIAS = {
    "Côte d'Ivoire": "Ivory Coast",
    "Turkiye": "Türkiye",
    "Republic of Ireland": "Ireland",
    "Cape Verde": "Cabo Verde",
    "Congo DR": "DR Congo",
    "Korea Republic": "South Korea",
    "The Gambia": "Gambia",
    "Curacao": "Curaçao",
    "Central African Rep.": "Central African Republic",
}
NATPL = {
    "Spain": "Hiszpania",
    "France": "Francja",
    "Italy": "Włochy",
    "Germany": "Niemcy",
    "Poland": "Polska",
    "England": "Anglia",
    "Norway": "Norwegia",
    "Sweden": "Szwecja",
    "Denmark": "Dania",
    "Serbia": "Serbia",
    "USA": "USA",
    "Netherlands": "Holandia",
    "Czechia": "Czechy",
    "Croatia": "Chorwacja",
    "Portugal": "Portugalia",
    "Romania": "Rumunia",
    "Belgium": "Belgia",
    "Austria": "Austria",
    "Brazil": "Brazylia",
    "Switzerland": "Szwajcaria",
    "Türkiye": "Turcja",
    "Greece": "Grecja",
    "Scotland": "Szkocja",
    "Nigeria": "Nigeria",
    "Senegal": "Senegal",
    "Ghana": "Ghana",
    "Bosnia and Herzegovina": "Bośnia i Hercegowina",
    "Argentina": "Argentyna",
    "Japan": "Japonia",
    "Slovakia": "Słowacja",
    "Morocco": "Maroko",
    "Ivory Coast": "Wybrzeże Kości Słoniowej",
    "Canada": "Kanada",
    "Mali": "Mali",
    "Cameroon": "Kamerun",
    "Iceland": "Islandia",
    "Hungary": "Węgry",
    "Slovenia": "Słowenia",
    "Finland": "Finlandia",
    "Colombia": "Kolumbia",
    "Ukraine": "Ukraina",
    "Kosovo": "Kosowo",
    "Ireland": "Irlandia",
    "Australia": "Australia",
    "Albania": "Albania",
    "Guinea": "Gwinea",
    "Wales": "Walia",
    "Algeria": "Algieria",
    "Montenegro": "Czarnogóra",
    "Uruguay": "Urugwaj",
    "North Macedonia": "Macedonia Północna",
    "Tunisia": "Tunezja",
    "Georgia": "Gruzja",
    "Venezuela": "Wenezuela",
    "Israel": "Izrael",
    "Northern Ireland": "Irlandia Północna",
    "Ecuador": "Ekwador",
    "Congo DR": "DR Konga",
    "DR Congo": "DR Konga",
    "Jamaica": "Jamajka",
    "Cyprus": "Cypr",
    "Cabo Verde": "Wyspy Zielonego Przylądka",
    "New Zealand": "Nowa Zelandia",
    "Guinea-Bissau": "Gwinea Bissau",
    "Bulgaria": "Bułgaria",
    "South Africa": "RPA",
    "South Korea": "Korea Południowa",
    "Mauritania": "Mauretania",
    "Russia": "Rosja",
    "Congo": "Kongo",
    "Iraq": "Irak",
    "Moldova": "Mołdawia",
    "Mexico": "Meksyk",
    "Peru": "Peru",
    "Estonia": "Estonia",
    "Paraguay": "Paragwaj",
    "Costa Rica": "Kostaryka",
    "Latvia": "Łotwa",
    "Lithuania": "Litwa",
    "Belarus": "Białoruś",
    "Armenia": "Armenia",
    "Egypt": "Egipt",
    "Faroe Islands": "Wyspy Owcze",
    "Luxembourg": "Luksemburg",
    "Suriname": "Surinam",
    "Gambia": "Gambia",
    "Chile": "Chile",
}
EU = {
    "Spain",
    "France",
    "Italy",
    "Germany",
    "Poland",
    "Sweden",
    "Denmark",
    "Netherlands",
    "Czechia",
    "Croatia",
    "Portugal",
    "Romania",
    "Belgium",
    "Austria",
    "Greece",
    "Slovakia",
    "Hungary",
    "Slovenia",
    "Finland",
    "Ireland",
    "Cyprus",
    "Bulgaria",
    "Estonia",
    "Latvia",
    "Lithuania",
    "Luxembourg",
    "Malta",
}
REG = {
    "skandynawia": (
        "Skandynawia",
        {"Norway", "Sweden", "Denmark", "Finland", "Iceland", "Faroe Islands"},
        {67, 59, 46},
    ),
    "balkany": (
        "Bałkany",
        {
            "Serbia",
            "Croatia",
            "Bosnia and Herzegovina",
            "Montenegro",
            "North Macedonia",
            "Albania",
            "Kosovo",
            "Slovenia",
            "Bulgaria",
        },
        {252, 182},
    ),
    "afryka": (
        "Afryka",
        {
            "Nigeria",
            "Senegal",
            "Ghana",
            "Morocco",
            "Ivory Coast",
            "Mali",
            "Cameroon",
            "Guinea",
            "Algeria",
            "Burkina Faso",
            "Tunisia",
            "Gambia",
            "Angola",
            "DR Congo",
            "Cabo Verde",
            "Guinea-Bissau",
            "South Africa",
            "Mauritania",
            "Congo",
            "Togo",
            "Comoros",
            "Uganda",
            "Gabon",
            "Madagascar",
            "Kenya",
            "Benin",
            "Zambia",
            "Zimbabwe",
            "Egypt",
            "Equatorial Guinea",
            "Central African Republic",
            "Eritrea",
            "Liberia",
            "Burundi",
            "Chad",
            "Mozambique",
            "Tanzania",
            "Mauritius",
            "Namibia",
            "Sierra Leone",
            "Somalia",
            "Malawi",
        },
        set(),
    ),
    "ameryka_pld": (
        "Ameryka Południowa",
        {
            "Brazil",
            "Argentina",
            "Colombia",
            "Uruguay",
            "Chile",
            "Venezuela",
            "Ecuador",
            "Peru",
            "Paraguay",
            "Bolivia",
            "Suriname",
            "Guyana",
        },
        set(),
    ),
    "polwysep": ("Hiszpania i Portugalia", {"Spain", "Portugal"}, {140, 87, 61}),
    "benelux": ("Benelux", {"Netherlands", "Belgium", "Luxembourg"}, {57, 40}),
    "niemieckojezyczne": (
        "Niemcy, Austria, Szwajcaria",
        {"Germany", "Austria", "Switzerland"},
        {146, 54, 38, 69},
    ),
    "azja": (
        "Azja",
        {
            "Japan",
            "South Korea",
            "Iraq",
            "Iran",
            "Indonesia",
            "Philippines",
            "Uzbekistan",
            "Syria",
            "Palestine",
            "Thailand",
            "Qatar",
            "Bangladesh",
        },
        set(),
    ),
}
ROLES = {
    "GK": ["Grający nogami", "Dominujący przedpole"],
    "CB": ["Wyprowadzający piłkę", "Od pojedynków", "Doskakujący"],
    "FB": ["Ofensywny", "Defensywny", "Rozgrywający"],
    "CM": ["Odbierający", "Rozgrywający", "Ofensywny"],
    "AM": ["Drybler", "Kreator", "Strzelec"],
    "ST": ["Egzekutor", "Wieża", "Łącznik"],
}
RK = {
    ("GK", "Grający nogami"): ("nogi", "bramkarz grający nogami"),
    ("GK", "Dominujący przedpole"): ("przedpole", "bramkarz dominujący na przedpolu"),
    ("CB", "Wyprowadzający piłkę"): ("wypro", "stoper wyprowadzający piłkę"),
    ("CB", "Od pojedynków"): ("pojed", "stoper od pojedynków"),
    ("CB", "Doskakujący"): ("dosk", "stoper doskakujący"),
    ("FB", "Ofensywny"): ("bofen", "boczny ofensywny"),
    ("FB", "Defensywny"): ("bdef", "boczny defensywny"),
    ("FB", "Rozgrywający"): ("brozg", "boczny rozgrywający"),
    ("CM", "Odbierający"): ("odb", "pomocnik odbierający"),
    ("CM", "Rozgrywający"): ("rozg", "pomocnik rozgrywający"),
    ("CM", "Ofensywny"): ("pofen", "pomocnik wchodzący w pole karne"),
    ("AM", "Drybler"): ("dryb", "drybler"),
    ("AM", "Kreator"): ("krea", "kreator"),
    ("AM", "Strzelec"): ("strz", "skrzydłowy strzelec"),
    ("ST", "Egzekutor"): ("egz", "egzekutor"),
    ("ST", "Wieża"): ("wieza", "napastnik wieża"),
    ("ST", "Łącznik"): ("lacz", "napastnik łącznik"),
}
_s = lambda k: (lambda p, d: p["st"][k][0] if p["st"] and k in p["st"] else None)
_x = lambda k: (lambda p, d: (d.get("x") or {}).get(k))
_p = lambda k: (lambda p, d: p.get(k))
_a = lambda k: (lambda p, d: (p["areas"] or {}).get(k))
# pole, etykieta, grupa, jednostka, miejsca, skad, mniej=lepiej, opis
R = [
    ("age", "Wiek", "Zawodnik", "lat", 0, _p("age"), 0, ""),
    (
        "height",
        "Wzrost",
        "Zawodnik",
        "cm",
        0,
        lambda p, d: d.get("height"),
        0,
        "Znany dla {n}% graczy",
    ),
    (
        "caps",
        "Mecze w reprezentacji",
        "Zawodnik",
        "n",
        0,
        lambda p, d: d.get("caps"),
        0,
        "Seniorska kadra, stan z połowy 2026",
    ),
    (
        "value",
        "Wartość rynkowa",
        "Rynek",
        "eur",
        1,
        _p("value"),
        0,
        "Szacunek FotMob, " + C_.PANEL["mies"],
    ),
    (
        "contract",
        "Kontrakt do",
        "Rynek",
        "date",
        0,
        lambda p, d: d.get("contract"),
        0,
        "Znany dla {n}% graczy",
    ),
    (
        "gap",
        "Cena niższa, niż wynika z gry",
        "Rynek",
        "%",
        0,
        lambda p, d: None if p["gap"] is None else 1 - 1 / (1 + p["gap"]),
        0,
        "O ile taniej niż gracze o podobnej grze, wieku i lidze",
    ),
    (
        "q50",
        "Prognoza zmiany wartości za rok",
        "Rynek",
        "%",
        0,
        lambda p, d: p["q"][2] if p["q"] else None,
        0,
        "Środek prognozy modelu",
    ),
    ("mv12", "Zmiana wartości w ostatnim roku", "Rynek", "%", 0, _x("mv12"), 0, ""),
    ("up", "Szansa na ruch do silniejszej ligi", "Rynek", "%", 0, _p("up"), 0, "W ciągu roku"),
    (
        "zas",
        "Zasięg Ekstraklasy",
        "Rynek",
        "pct",
        0,
        _p("zas"),
        0,
        "Ilu graczy na 100, którzy naprawdę tu przyszli, było trudniej ściągnąć. Od 20 realny. Liczy się liga, poziom, wiek, minuty, cena i zamożność klubu",
    ),
    (
        "ppl",
        "Szansa na regularną grę w Ekstraklasie",
        "Rynek",
        "%",
        0,
        _p("ppl"),
        0,
        "Szansa na połowę minut, jeśli kupi go przeciętny klub Ekstraklasy",
    ),
    (
        "lvl",
        "Poziom w swojej lidze",
        "Gra i forma",
        "pct",
        0,
        lambda p, d: p["lvl"] if p["lvl"] is not None else p["own"],
        0,
        "Lepszy niż taki odsetek graczy na pozycji",
    ),
    (
        "form",
        "Forma",
        "Gra i forma",
        "form",
        2,
        _p("form"),
        0,
        "Ostatnie 8 występów wobec reszty roku. Opis: w testach nie zapowiadała kolejnych meczów",
    ),
    (
        "prog",
        "Rozwój rok do roku",
        "Gra i forma",
        "pct",
        0,
        _x("prog"),
        0,
        "Jak bardzo poprawił oceny na tle ligi",
    ),
    (
        "cons",
        "Równość formy",
        "Gra i forma",
        "pct",
        0,
        _x("cons"),
        0,
        "Im wyżej, tym mniejsze wahania ocen",
    ),
    ("mins", "Minuty w ostatnim roku", "Gra i forma", "min", 0, _p("mins"), 0, ""),
    (
        "share",
        "Udział w minutach drużyny",
        "Gra i forma",
        "%",
        0,
        _p("share"),
        0,
        "Ostatnie 12 miesięcy",
    ),
    ("s120", "Udział w minutach, ostatnie 4 miesiące", "Gra i forma", "%", 0, _p("s120"), 0, ""),
    (
        "startp",
        "Występy od początku",
        "Gra i forma",
        "%",
        0,
        _x("startp"),
        0,
        "Odsetek występów w wyjściowym składzie",
    ),
    (
        "injm",
        "Mecze opuszczone przez urazy",
        "Gra i forma",
        "n",
        0,
        _x("injm"),
        1,
        "Ostatnie 12 miesięcy, tylko zgłoszone przed meczem. Zgłoszenia przed meczem i historia z Transfermarkt; u części graczy brak danych",
    ),
    (
        "injd",
        "Dni przerwy przez urazy",
        "Gra i forma",
        "n",
        0,
        _x("injd"),
        1,
        "Ostatnie 12 miesięcy, z Transfermarkt. Znane dla {n}% graczy",
    ),
    (
        "speed",
        "Prędkość maksymalna (km/h)",
        "Motoryka",
        "n",
        1,
        _x("speed"),
        0,
        "Oficjalne dane Ekstraklasy z sezonu 2025/26",
    ),
    (
        "spr",
        "Sprinty",
        "Motoryka",
        "90",
        1,
        _x("spr"),
        0,
        "Oficjalne dane Ekstraklasy z sezonu 2025/26",
    ),
    (
        "km",
        "Kilometry na mecz",
        "Motoryka",
        "n",
        1,
        _x("km"),
        0,
        "Oficjalne dane Ekstraklasy z sezonu 2025/26",
    ),
    (
        "cupm",
        "Minuty w europejskich pucharach",
        "Gra i forma",
        "min",
        0,
        _x("cupm"),
        0,
        "Liga Mistrzów, Europy i Konferencji, ostatnie 12 miesięcy, bez eliminacji",
    ),
    ("gs", "Gole w tym sezonie", "Strzelanie", "n", 0, _x("gs"), 0, ""),
    (
        "g12",
        "Gole w ostatnich 12 miesiącach",
        "Strzelanie",
        "n",
        0,
        _x("g12"),
        0,
        "Tylko rozgrywki ligowe",
    ),
    (
        "cupg",
        "Gole w europejskich pucharach",
        "Strzelanie",
        "n",
        0,
        _x("cupg"),
        0,
        "Ostatnie 12 miesięcy, bez eliminacji",
    ),
    (
        "sg",
        "Gole, średnio na sezon",
        "Strzelanie",
        "n",
        1,
        _p("sg"),
        0,
        "Średnia z sezonów z min. 600 minutami",
    ),
    ("ga12", "Gole i asysty w 12 miesięcy", "Strzelanie", "n", 0, _x("ga12"), 0, ""),
    ("ga90", "Gole i asysty", "Strzelanie", "90", 2, _x("ga90"), 0, ""),
    ("goals", "Gole", "Strzelanie", "90", 2, _s("goals"), 0, ""),
    (
        "xg",
        "xG bez karnych",
        "Strzelanie",
        "90",
        2,
        _s("xg_non_penalty"),
        0,
        "Jakość okazji strzeleckich",
    ),
    (
        "over",
        "Gole ponad xG",
        "Strzelanie",
        "n",
        1,
        _x("over"),
        0,
        "Bez karnych, 12 miesięcy. Rzadko powtarza się w kolejnym roku",
    ),
    ("shots", "Strzały", "Strzelanie", "90", 1, _s("total_shots"), 0, ""),
    ("sot", "Celne strzały", "Strzelanie", "90", 1, _x("shots_on_target"), 0, ""),
    (
        "conv",
        "Skuteczność strzałów",
        "Strzelanie",
        "%",
        0,
        _x("conv"),
        0,
        "Gole na strzał, bez karnych, min. 15 strzałów",
    ),
    ("xgs", "xG na strzał", "Strzelanie", "n", 2, _x("xgs"), 0, "Czy strzela z dobrych pozycji"),
    ("dist", "Średni dystans strzału", "Strzelanie", "m", 1, _x("dist"), 0, "W metrach"),
    (
        "box",
        "Kontakty w polu karnym",
        "Strzelanie",
        "90",
        1,
        _s("touches_in_opposition_box"),
        0,
        "",
    ),
    ("hg", "Gole głową", "Strzelanie", "n", 0, _x("hg"), 0, "12 miesięcy"),
    ("lg", "Gole lewą nogą", "Strzelanie", "n", 0, _x("lg"), 0, "12 miesięcy"),
    ("rg", "Gole prawą nogą", "Strzelanie", "n", 0, _x("rg"), 0, "12 miesięcy"),
    (
        "outg",
        "Gole zza pola karnego",
        "Strzelanie",
        "n",
        0,
        _x("outg"),
        0,
        "Z ponad 18 metrów, 12 miesięcy",
    ),
    ("subg", "Gole po wejściu z ławki", "Strzelanie", "n", 0, _x("subg"), 0, "12 miesięcy"),
    ("bcm", "Zmarnowane setki", "Strzelanie", "90", 2, _x("big_chances_missed"), 1, ""),
    ("as", "Asysty w tym sezonie", "Kreacja i podania", "n", 0, _x("as"), 0, ""),
    ("a12", "Asysty w ostatnich 12 miesiącach", "Kreacja i podania", "n", 0, _x("a12"), 0, ""),
    (
        "sa",
        "Asysty, średnio na sezon",
        "Kreacja i podania",
        "n",
        1,
        _p("sa"),
        0,
        "Średnia z sezonów z min. 600 minutami",
    ),
    ("xa", "xA", "Kreacja i podania", "90", 2, _s("xa"), 0, "Oczekiwane asysty"),
    (
        "chances",
        "Wykreowane szanse",
        "Kreacja i podania",
        "90",
        1,
        _s("chances_created"),
        0,
        "Kluczowe podania",
    ),
    ("bcc", "Wykreowane setki", "Kreacja i podania", "90", 2, _x("big_chances_created"), 0, ""),
    ("passes", "Celne podania", "Kreacja i podania", "90", 0, _s("passes_completed"), 0, ""),
    ("passp", "Celność podań", "Kreacja i podania", "%", 0, _s("pass_acc"), 0, ""),
    (
        "f3",
        "Podania w tercję ataku",
        "Kreacja i podania",
        "90",
        1,
        _s("passes_into_final_third"),
        0,
        "",
    ),
    (
        "long",
        "Celne długie podania",
        "Kreacja i podania",
        "90",
        1,
        _x("long_balls_completed"),
        0,
        "",
    ),
    ("longp", "Celność długich podań", "Kreacja i podania", "%", 0, _s("longp"), 0, ""),
    ("cross", "Celne dośrodkowania", "Kreacja i podania", "90", 1, _s("crosses_completed"), 0, ""),
    (
        "crossp",
        "Celność dośrodkowań",
        "Kreacja i podania",
        "%",
        0,
        _x("crossp"),
        0,
        "Słabo powtarza się rok do roku. Lepiej patrzeć na liczbę celnych dośrodkowań",
    ),
    ("touch", "Kontakty z piłką", "Kreacja i podania", "90", 0, _x("touches"), 0, ""),
    (
        "drib",
        "Udane dryblingi",
        "Drybling i utrzymanie piłki",
        "90",
        1,
        _s("dribbles_succeeded"),
        0,
        "",
    ),
    (
        "dribp",
        "Skuteczność dryblingu",
        "Drybling i utrzymanie piłki",
        "%",
        0,
        _s("drib"),
        0,
        "Słabo powtarza się rok do roku. Lepiej patrzeć na liczbę udanych dryblingów",
    ),
    ("fouled", "Wywalczone faule", "Drybling i utrzymanie piłki", "90", 1, _s("was_fouled"), 0, ""),
    (
        "lost",
        "Straty piłki",
        "Drybling i utrzymanie piłki",
        "90",
        1,
        _x("dispossessed"),
        1,
        "Odebrane mu piłki",
    ),
    (
        "keep",
        "Kontakty na jedną stratę",
        "Drybling i utrzymanie piłki",
        "n",
        0,
        _x("keep"),
        0,
        "Im więcej, tym pewniejszy przy piłce",
    ),
    ("tack", "Odbiory", "Obrona i pojedynki", "90", 1, _s("tackles"), 0, ""),
    ("inter", "Przechwyty", "Obrona i pojedynki", "90", 1, _s("interceptions"), 0, ""),
    ("recov", "Odzyskane piłki", "Obrona i pojedynki", "90", 1, _s("recoveries"), 0, ""),
    ("clear", "Wybicia", "Obrona i pojedynki", "90", 1, _s("clearances"), 0, ""),
    ("block", "Bloki", "Obrona i pojedynki", "90", 1, _x("blocks"), 0, ""),
    ("past", "Dał się minąć", "Obrona i pojedynki", "90", 1, _x("dribbled_past"), 1, ""),
    ("duel", "Wygrane pojedynki", "Obrona i pojedynki", "%", 0, _s("duel"), 0, ""),
    ("ground", "Wygrane pojedynki na ziemi", "Obrona i pojedynki", "%", 0, _x("groundp"), 0, ""),
    ("air", "Wygrane w powietrzu", "Obrona i pojedynki", "90", 1, _s("aerial_duels_won"), 0, ""),
    ("airp", "Skuteczność w powietrzu", "Obrona i pojedynki", "%", 0, _s("aer"), 0, ""),
    ("foul", "Faule", "Dyscyplina i stałe fragmenty", "90", 1, _x("fouls_committed"), 1, ""),
    ("card", "Żółte kartki", "Dyscyplina i stałe fragmenty", "90", 2, _x("cards90"), 1, ""),
    ("corner", "Wykonywane rożne", "Dyscyplina i stałe fragmenty", "90", 1, _x("corners90"), 0, ""),
    ("pk", "Gole z karnych", "Dyscyplina i stałe fragmenty", "n", 0, _x("pk"), 0, "12 miesięcy"),
    (
        "fks",
        "Strzały z rzutów wolnych",
        "Dyscyplina i stałe fragmenty",
        "n",
        0,
        _x("fks"),
        0,
        "12 miesięcy",
    ),
    (
        "fkg",
        "Gole z rzutów wolnych",
        "Dyscyplina i stałe fragmenty",
        "n",
        0,
        _x("fkg"),
        0,
        "12 miesięcy",
    ),
    (
        "savep",
        "Skuteczność interwencji",
        "Bramkarz",
        "%",
        0,
        _s("savep"),
        0,
        "Prawie nie powtarza się rok do roku, traktuj jako opis",
    ),
    ("claims", "Wyłapane piłki górne", "Bramkarz", "90", 1, _s("high_claims"), 0, ""),
    ("sweep", "Akcje poza polem bramkowym", "Bramkarz", "90", 1, _x("acted_as_sweeper"), 0, ""),
]
R += [
    (
        "ar_" + k,
        l,
        "Ogólny profil",
        "pct",
        0,
        _a(n),
        0,
        "Średnia kilku statystyk na tle ligi i pozycji",
    )
    for k, n, l in (
        ("fin", "Finalizacja", "Finalizacja"),
        ("kre", "Kreacja", "Kreacja"),
        ("gra", "Gra piłką", "Gra piłką"),
        ("dry", "Drybling", "Drybling"),
        ("poj", "Pojedynki", "Pojedynki"),
        ("obr", "Obrona", "Obrona"),
    )
]


def b2b(p, d):
    a = p["areas"] or {}
    z = [a.get(k) for k in ("Obrona", "Pojedynki", "Finalizacja", "Kreacja")]
    return (
        None
        if None in z or p["g"] == "GK"
        else round((min(z[0], z[1]) + max(z[0], z[1])) / 4 + max(z[2], z[3]) / 2)
    )


R += [
    (
        "b2b",
        "Gra od pola do pola",
        "Ogólny profil",
        "pct",
        0,
        b2b,
        0,
        "Łączy grę w obronie z wejściami pod bramkę rywala",
    )
] + [
    (
        "r_" + RK[g, r][0],
        r,
        "Rola: "
        + {
            "GK": "bramkarz",
            "CB": "stoper",
            "FB": "boczny",
            "CM": "pomocnik",
            "AM": "skrzydłowy",
            "ST": "napastnik",
        }[g],
        "pct",
        0,
        (lambda g, r: lambda p, d: (p["roles"] or {}).get(r) if p["g"] == g else None)(g, r),
        0,
        RK[g, r][1],
    )
    for g in ROLES
    for r in ROLES[g]
]
F = {r[0]: dict(k=r[0], l=r[1], g=r[2], u=r[3], d=r[4], low=r[6], h=r[7]) for r in R}
CAT = {
    "pos": "Pozycja",
    "foot": "Lepsza noga",
    "lig": "Liga",
    "nat": "Narodowość",
    "reg": "Region",
    "kraj": "Kraj",
    "club": "Klub",
    "eu": "Paszport UE (wg narodowości)",
    "inv": "Odwrócony skrzydłowy",
    "multi": "Gra na kilku pozycjach",
    "capt": "",
    "now": "Teraz niedostępny",
    "loan": "Na wypożyczeniu",
    "txt": "Nazwisko lub klub",
}
KRL = {
    "Sweden": 67,
    "Norway": 59,
    "Denmark": 46,
    "Czechia": 122,
    "Austria": 38,
    "Switzerland": 69,
    "Croatia": 252,
    "Romania": 189,
    "Hungary": 212,
    "Serbia": 182,
    "Cyprus": 136,
    "Belgium": 40,
    "Netherlands": 57,
    "Portugal": 61,
    "Türkiye": 71,
    "Greece": 135,
    "Scotland": 64,
    "USA": 130,
    "Poland": 196,
    "Germany": (146, 54),
    "Spain": (140, 87),
    "Italy": (86, 55),
    "France": (110, 53),
    "England": (48, 47),
}
GRP = {
    "BR": "GK",
    "SO": "CB",
    "LO": "FB",
    "PO": "FB",
    "LW": "FB",
    "PW": "FB",
    "DP": "CM",
    "SP": "CM",
    "OP": "AM",
    "LS": "AM",
    "PS": "AM",
    "N": "ST",
}


def ref(C):
    """grupa porownawcza wynikajaca z szukanej pozycji"""
    for c in C:
        if c["f"] == "pos" and not c.get("no") and not c.get("extra"):
            g = {GRP[k] for k in c.get("in") or [] if k in GRP}
            return g.pop() if len(g) == 1 else ""
    return ""


class Data:
    def __init__(s, P, D):
        s.P = P
        s.ix = {p["id"]: i for i, p in enumerate(P)}
        n = len(P)
        s.D = D = [D.get(str(p["id"])) or {} for p in P]
        for p in P:
            p["nat"] = ALIAS.get(p["nat"], p["nat"])
        s.V = {}
        s.Q = {}
        s.date = {}
        for r in R:
            z = [r[5](p, d) for p, d in zip(P, D)]
            if r[3] == "date":
                s.date[r[0]] = np.array(
                    [int(v[:4]) * 100 + int(v[5:7]) if v else np.nan for v in z], float
                )
                s.V[r[0]] = s.date[r[0]]
            else:
                s.V[r[0]] = np.array([np.nan if v is None else v for v in z], float)
        for k in ("height", "contract", "injd"):
            F[k]["h"] = F[k]["h"].split("Znan")[0]
        for k in ("height", "contract", "injd"):
            F[k]["h"] += f"Znane dla {np.mean(~np.isnan(s.V[k]))*100:.0f}% graczy"
        s.g = np.array([p["g"] for p in P])
        s.lig = np.array([p["lig"] for p in P])
        s.ek = np.array([p["ek"] for p in P])
        s.team = np.array([p["team"] or 0 for p in P])
        s.mins = s.V["mins"]
        ok = s.mins >= 450
        key = np.array([f"{a}|{b}" for a, b in zip(s.g, s.lig)])
        groups = [np.where(key == k)[0] for k in np.unique(key)]
        for k, f in F.items():
            if (
                f["u"] in ("90", "%", "n", "m")
                and f["g"] not in ("Rynek", "Zawodnik")
                and k not in ("share", "s120", "startp")
                and not k.startswith(("ar_", "r_"))
            ):
                if f["u"] in ("90", "%"):
                    s.V[k] = np.where(
                        ok, s.V[k], np.nan
                    )  # z kilku meczow nie liczymy statystyk na mecz
                q = np.full(n, np.nan)
                v = s.V[k]
                for i in groups:
                    r = np.sort(v[i][ok[i] & ~np.isnan(v[i])])
                    if len(r) < 8:
                        continue
                    x = v[i]
                    o = (
                        (np.searchsorted(r, x, "left") + np.searchsorted(r, x, "right"))
                        / 2
                        / len(r)
                        * 100
                    )
                    o = np.clip(100 - o if f["low"] else o, 1, 99)
                    o[np.isnan(x)] = np.nan
                    q[i] = o
                s.Q[k] = q
                f["p"] = 1
        # pozycje: udzial minut; bez danych o ustawieniu bierzemy glowna pozycje z grupy
        dflt = {"GK": ["BR"], "CB": ["SO"], "CM": ["SP"], "ST": ["N"]}
        s.pos = []
        for p, d in zip(P, D):
            o = d.get("pos")
            if not o:
                sd = p.get("side")
                o = {
                    k: 1.0
                    for k in dflt.get(
                        p["g"],
                        {
                            "FB": {"L": ["LO"], "P": ["PO"]},
                            "AM": {"L": ["LS"], "P": ["PS"], "O": ["OP"]},
                        }
                        .get(p["g"], {})
                        .get(sd, ["LO", "PO"] if p["g"] == "FB" else ["OP"]),
                    )
                }
            s.pos.append(o)
        s.PM = {k: np.array([o.get(k, 0.0) for o in s.pos]) for k in POS}
        s.main = [max(o, key=o.get) if o else None for o in s.pos]
        s.foot = np.array([d.get("foot") or "" for d in D])
        s.nat = np.array([p["nat"] or "" for p in P])
        s.inv = np.array(
            [
                (m == "LS" and f == "right") or (m == "PS" and f == "left")
                for m, f in zip(s.main, s.foot)
            ]
        )
        s.multi = np.array([sum(v >= 0.12 for v in o.values()) for o in s.pos])
        s.now = np.array([bool(d.get("now")) for d in D])
        s.loan = np.array([bool(p.get("loan")) for p in P])
        import unicodedata

        nz = lambda t: "".join(
            c
            for c in unicodedata.normalize(
                "NFD", t.lower().replace("ł", "l").replace("ø", "o").replace("đ", "d")
            )
            if not unicodedata.combining(c)
        )
        s.txt = [nz(p["name"] + " " + (p["club"] or "")) for p in P]
        s.hist = {}
        s.qc = {}
        for k, f in F.items():
            if f["u"] == "date":
                continue
            h = {}
            for g in [""] + G:
                m = (ok & (s.g == g)) if g else ok
                v = s.V[k][m]
                v = v[~np.isnan(v)]
                if len(v) < 30:
                    continue
                a, b = np.quantile(v, [0.005, 0.99])
                b = b if b > a else a + 1
                c, _ = np.histogram(v.clip(a, b), bins=24, range=(a, b))
                dg = lambda x: float("%.4g" % x)
                h[g] = dict(
                    a=dg(a),
                    b=dg(b),
                    c=(c / c.max() * 100).round().astype(int).tolist(),
                    q=[dg(x) for x in np.quantile(v, [0.1, 0.25, 0.5, 0.75, 0.9])],
                )
            s.hist[k] = h

    def pct(s, k, g=""):
        """percentyl w lidze wobec graczy z pozycji g; bez g wobec wlasnej pozycji. Zeby bocznego obronce szukanego na skrzydlo porownac ze skrzydlowymi"""
        if not g or k not in s.Q:
            return s.Q.get(k)
        if (k, g) not in s.qc:
            v = s.V[k]
            q = np.full(len(v), np.nan)
            ok = s.mins >= 450
            for l in np.unique(s.lig):
                i = np.where(s.lig == l)[0]
                r = np.sort(v[i][ok[i] & (s.g[i] == g) & ~np.isnan(v[i])])
                if len(r) < 8:
                    continue
                x = v[i]
                o = (
                    (np.searchsorted(r, x, "left") + np.searchsorted(r, x, "right"))
                    / 2
                    / len(r)
                    * 100
                )
                o = np.clip(100 - o if F[k]["low"] else o, 1, 99)
                o[np.isnan(x)] = np.nan
                q[i] = o
            s.qc[k, g] = q
        return s.qc[k, g]

    def mask(s, c):
        f = c["f"]
        n = len(s.P)
        I = c.get("in") or []
        if f in F:
            v = s.pct(f, c.get("g", "")) if c.get("m") == "p" and f in s.Q else s.V[f]
            lo, hi = c.get("lo"), c.get("hi")
            m = ~np.isnan(v)
            if lo is not None:
                m &= v >= lo - 1e-9
            if hi is not None:
                m &= (
                    (v < hi)
                    if c.get("strict")
                    else (v <= (hi + 0.999 if f == "age" and float(hi).is_integer() else hi) + 1e-9)
                )
        elif f == "pos":
            t = c.get("min") or 0.25
            z = [s.PM[k] >= t for k in I if k in s.PM]
            m = (
                np.logical_and.reduce(z)
                if c.get("all")
                else (
                    (np.sum([s.PM[k] for k in I if k in s.PM], axis=0) >= max(t, 0.0))
                    if z
                    else np.ones(n, bool)
                )
            )
        elif f == "foot":
            m = np.isin(s.foot, I)
        elif f == "lig":
            m = np.isin(s.lig, I)
        elif f == "nat":
            m = np.isin(s.nat, I)
        elif f == "club":
            m = np.isin(s.team, I)
        elif f == "reg":
            m = np.logical_or.reduce(
                [
                    np.isin(s.nat, list(REG[k][1])) | np.isin(s.lig, list(REG[k][2]))
                    for k in I
                    if k in REG
                ]
                + [np.zeros(n, bool)]
            )
        elif f == "kraj":
            m = np.isin(s.nat, I) | np.isin(
                s.lig,
                [
                    l
                    for k in I
                    if k in KRL
                    for l in (KRL[k] if isinstance(KRL[k], tuple) else (KRL[k],))
                ],
            )
        elif f == "any":
            m = np.logical_or.reduce([s.mask(k) for k in c["of"]])
        elif f == "eu":
            m = np.isin(s.nat, list(EU))
        elif f == "inv":
            m = s.inv
        elif f == "multi":
            m = s.multi >= (c.get("lo") or 2)
        elif f == "now":
            m = s.now
        elif f == "loan":
            m = s.loan
        elif f == "txt":
            w = c.get("q", "").split()
            m = np.array([all(x in t for x in w) for t in s.txt])
        else:
            m = np.ones(n, bool)
        return ~m if c.get("no") and f not in F else m

    def unknown(s, c):
        f = c["f"]
        return (
            np.isnan(s.pct(f, c.get("g", "")) if c.get("m") == "p" and f in s.Q else s.V[f])
            if f in F
            else (s.foot == "") if f == "foot" else np.zeros(len(s.P), bool)
        )

    def miss(s, c):
        """jak daleko od warunku, w jednostkach typowego rozrzutu; inf dla kategorii"""
        f = c["f"]
        n = len(s.P)
        if f not in F:
            return np.full(n, np.inf)
        p = c.get("m") == "p" and f in s.Q
        v = s.pct(f, c.get("g", "")) if p else s.V[f]
        lo, hi = c.get("lo"), c.get("hi")
        sc = (
            22
            if p or F[f]["u"] == "pct"
            else 5 if f == "height" else 2.2 if f == "age" else 60 if f == "contract" else None
        )
        if f == "value":
            d = (
                np.maximum(
                    np.log(np.maximum(lo or 1, 1) / np.maximum(v, 1)) if lo else 0,
                    np.log(np.maximum(v, 1) / hi) if hi else 0,
                )
                / 0.45
            )
        else:
            if sc is None:
                q = np.nanquantile(v, [0.25, 0.75])
                sc = max((q[1] - q[0]) * 0.7, 1e-3)
            d = (
                np.maximum(
                    lo - v if lo is not None else -np.inf, v - hi if hi is not None else -np.inf
                )
                / sc
            )
        return np.where(np.isnan(v), np.inf, np.maximum(d, 0))


SETS = {
    frozenset(k.split()): v
    for k, v in {
        "LO PO LW PW": "boczny obrońca lub wahadłowy",
        "LO PO": "boczny obrońca",
        "LW PW": "wahadłowy",
        "LO LW": "lewy obrońca lub wahadłowy",
        "PO PW": "prawy obrońca lub wahadłowy",
        "LS PS": "skrzydłowy",
        "LS PS OP": "skrzydłowy lub ofensywny pomocnik",
        "DP SP": "defensywny lub środkowy pomocnik",
        "DP SP OP": "pomocnik",
        "SO LO PO LW PW": "obrońca",
        "LO LW LS": "lewa strona",
        "PO PW PS": "prawa strona",
    }.items()
}
MONTH = "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia".split()


def fmt(k, v, m="v", unit=True):
    if v is None or v != v:
        return "brak danych"
    f = F[k]
    u = f["u"]
    t = lambda x, d: (f"{x:.{d}f}".rstrip("0").rstrip(".") if d else f"{x:.0f}").replace(".", ",")
    if m == "p":
        return f"{v:.0f}"
    if u == "eur":
        return t(v / 1e6, 2) + " mln €" if v >= 1e6 else t(v / 1e3, 0) + " tys. €"
    if u == "%":
        return t(v * 100, 0) + "%"
    if u == "date":
        return f"{MONTH[int(v)%100-1]} {int(v)//100}"
    if u == "form":
        return "w górę" if v >= 1.28 else "w dół" if v <= -1.28 else "stabilna"
    s = t(int(v) if k == "age" else v, 2 if u in ("90", "n") and f["d"] else f["d"])
    return s + (
        {"lat": " lat", "cm": " cm", "min": " min", "90": " na mecz", "m": " m"}.get(u, "")
        if unit
        else ""
    )


def label(c, D=None):
    f = c["f"]
    I = c.get("in") or []
    if f in F:
        a = F[f]
        lo, hi, m = c.get("lo"), c.get("hi"), c.get("m", "v")
        q = lambda v: fmt(f, v, m)
        if f == "zas" and hi is None:
            return (
                "w zasięgu Ekstraklasy" if lo == 20 else f"zasięg Ekstraklasy: od {lo:.0f} na 100"
            )
        if f == "form":
            return "ostatnio lepiej niż zwykle" if lo is not None else "ostatnio słabiej niż zwykle"
        if f == "age":
            return (
                f"{lo:g}–{hi:g} lat"
                if lo is not None and hi is not None
                else (
                    f"poniżej {hi:g} lat"
                    if c.get("strict")
                    else f"do {hi:g} lat" if hi is not None else f"od {lo:g} lat"
                )
            )
        if f == "contract":
            return "kontrakt " + (
                f"od {q(lo)} do {q(hi)}"
                if lo and hi
                else f"najpóźniej do {q(hi)}" if hi else f"co najmniej do {q(lo)}"
            )
        if m == "p" or a["u"] == "pct":
            n = a["l"] if not f.startswith("r_") else "rola: " + a["h"]
            n = n if n[0:2] in ("xG", "xA") else n[0].lower() + n[1:]
            if m == "p" and a["low"] and lo is not None and hi is None:
                n = {
                    "lost": "mało strat",
                    "foul": "mało fauli",
                    "card": "mało kartek",
                    "past": "rzadko daje się minąć",
                    "bcm": "rzadko marnuje setki",
                    "err": "mało błędów",
                    "injm": "mało urazów",
                }.get(f, n)
            return f"{n}: " + (
                f"{lo:.0f}–{hi:.0f} percentyl"
                if lo is not None and hi is not None
                else (
                    f"lepiej niż {lo:.0f}% ligi"
                    if lo is not None
                    else f"słabiej niż {100-hi:.0f}% ligi"
                )
            )
        n = a["l"] if a["l"][:2] in ("xG", "xA") else a["l"][0].lower() + a["l"][1:]
        return f"{n}: " + (
            f"{q(lo)} – {q(hi)}"
            if lo is not None and hi is not None
            else f"od {q(lo)}" if lo is not None else f"do {q(hi)}"
        )
    no = "poza: " if c.get("no") else ""
    if f == "pos" and not c.get("all") and frozenset(I) in SETS:
        return no + SETS[frozenset(I)]
    if f == "pos":
        return no + (" i ".join if c.get("all") else " lub ".join)(POS[k] for k in I if k in POS)
    if f == "foot":
        return no + " lub ".join(FOOT[k] for k in I)
    if f == "lig":
        return ("poza ligą: " if no else "liga: ") + ", ".join(LEAGUE.get(k, "?") for k in I)
    if f == "nat":
        return ("narodowość inna niż: " if no else "narodowość: ") + ", ".join(
            NATPL.get(k, k) for k in I
        )
    if f == "any":
        return " lub ".join(label(k, D) for k in c["of"])
    if f == "kraj":
        return (
            no
            + ", ".join(NATPL.get(k, k) for k in I)
            + (" (liga lub narodowość)" if any(k in KRL for k in I) else "")
        )
    if f == "reg":
        return (
            no
            + ", ".join(REG[k][0] for k in I if k in REG)
            + (" (liga lub narodowość)" if any(REG[k][2] for k in I if k in REG) else "")
        )
    if f == "club":
        return ("poza klubem: " if no else "klub: ") + ", ".join(
            (D.clubs.get(k, "?") if D else str(k)) for k in I
        )
    if f == "multi":
        return f"gra na co najmniej {c.get('lo') or 2} pozycjach"
    if f == "txt":
        return "nazwisko lub klub: " + c.get("q", "")
    return (
        {
            "eu": "paszport UE",
            "inv": "odwrócony skrzydłowy",
            "now": "teraz niedostępny",
            "loan": "na wypożyczeniu",
        }
        if not no
        else {
            "eu": "spoza UE",
            "inv": "skrzydłowy nieodwrócony",
            "now": "dostępny do gry",
            "loan": "nie jest na wypożyczeniu",
        }
    ).get(f, f)
