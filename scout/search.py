"""Zwykle zdanie skauta -> lista warunkow (tych samych, ktorych uzywaja filtry). Wszystko, czego nie rozumiemy, jest nazwane, a nie ukryte."""

from engine import czas as CZ
import re, unicodedata, math, difflib, numpy as np
from .fields import ref, F, POS, REG, NATPL, Data, label, fmt
import re as _re, functools


class _Fast:
    """pamiec skompilowanych wzorcow: standardowa mieści 512, a slownik skauta ma ich wiecej"""

    compile = staticmethod(functools.lru_cache(None)(_re.compile))
    escape = staticmethod(_re.escape)

    def __getattr__(s, n):
        return lambda rx, *a: getattr(s.compile(rx), n)(*a)


re = _Fast()
nz = lambda s: "".join(
    c
    for c in unicodedata.normalize(
        "NFD", s.lower().replace("ł", "l").replace("ø", "o").replace("đ", "d")
    )
    if not unicodedata.combining(c)
)
C_ = re.compile
# ---- slowniki ----
EN = [
    (r"left[- ]?footed", "lewonozny"),
    (r"right[- ]?footed", "prawonozny"),
    (r"left[- ]?back\w*", "lewy obronca"),
    (r"right[- ]?back\w*", "prawy obronca"),
    (r"cent(?:er|re)[- ]?back\w*", "stoper"),
    (r"left winger\w*", "lewy skrzydlowy"),
    (r"right winger\w*", "prawy skrzydlowy"),
    (r"wingers?", "skrzydlowy"),
    (r"strikers?", "napastnik"),
    (r"goalkeepers?|keepers?", "bramkarz"),
    (r"midfielders?", "pomocnik"),
    (r"defenders?", "obronca"),
    (r"under|below", "ponizej"),
    (r"over|above|at least", "min"),
    (r"years? old", "lat"),
    (r"goals", "goli"),
    (r"assists", "asyst"),
    (r"per game", "na mecz"),
    (r"with", "z"),
    (r"and", "i"),
    (r"young", "mlody"),
    (r"cheap", "tani"),
    (r"dribbles", "dryblingow"),
    (r"tackles", "odbiorow"),
]
NUM_ = {
    "jeden": 1,
    "jedna": 1,
    "dwa": 2,
    "dwie": 2,
    "dwoch": 2,
    "trzy": 3,
    "trzech": 3,
    "cztery": 4,
    "czterech": 4,
    "piec": 5,
    "pieciu": 5,
    "szesc": 6,
    "szesciu": 6,
    "siedem": 7,
    "siedmiu": 7,
    "osiem": 8,
    "osmiu": 8,
    "dziewiec": 9,
    "dziesiec": 10,
    "dziesieciu": 10,
    "pietnascie": 15,
    "dwadziescia": 20,
    "dwudziestu": 20,
}
# statystyka: pole -> (rzeczownik / nazwa, czasownik lub cecha, pole procentowe)
ST = [
    (
        "over",
        r"(?:strzela\w* |goli |zdobywa\w* )?(?:wiecej|lepiej|powyzej|ponad)(?: goli)?(?: niz)?(?: (?:wynika|wskazuje|pokazuje|sugeruje|oczekiwan\w*))*(?: z| na)?(?: jego)? xg",
        r"(?:strzela\w* |zdobywa\w* )?(?:wiecej|powyzej|ponad|lepiej)(?: goli)?(?: niz)?(?: \w+){0,2} (?:xg|oczekiwan\w*|sytuacj\w*)|przekracza\w* xg",
        None,
    ),
    (
        "ga12",
        r"(?:gol\w*|bram\w*)(?: i | plus |\+|/| lub )asyst\w*(?: lacznie| razem)?|g ?\+ ?a|punkt\w* (?:w )?(?:klasyfikacji )?kanadyjsk\w*|udzial\w* przy (?:golach|bramkach)",
        None,
        None,
    ),
    (
        "hg",
        r"(?:gol\w*|bram\w*) (?:strzelon\w* )?glowa|(?:strzela\w*|zdobywa\w*) glowa",
        r"strzela\w* glowa",
        None,
    ),
    (
        "outg",
        r"(?:gol\w*|bram\w*|strzela\w*|uderze\w*|strzal\w*) (?:zza pola(?: karnego)?|z dystansu|z daleka)|(?:dobr\w* )?(?:uderzenie|strzal) z dystansu",
        None,
        None,
    ),
    (
        "fks",
        r"(?:strzal\w* z )?(?:rzut\w* )?woln(?:e|ych)|wolnych",
        r"wykonuj\w* (?:rzuty )?wolne",
        None,
    ),
    (
        "pk",
        r"(?:gol\w* z )?(?:rzut\w* )?karn(?:e|ych)(?! w)",
        r"(?:wykonuj\w*|strzela\w*|egzekwuj\w*) (?:rzut\w* )?karn(?:e|ych)",
        None,
    ),
    (
        "corner",
        r"(?:rzut\w* )?rozn(?:e|ych)|stal\w* fragment\w*",
        r"(?:wykonuj\w*|bij\w*) (?:rzuty )?(?:rozne|stale fragmenty)",
        None,
    ),
    (
        "subg",
        r"gol\w* (?:z lawki|po wejsciu(?: z lawki)?|jako rezerwowy)",
        r"(?:joker|strzela\w* z lawki)",
        None,
    ),
    ("xg", r"xg(?: bez karnych)?|expected goals|oczekiwan\w* gol\w*", None, None),
    ("xa", r"xa|oczekiwan\w* asyst\w*|expected assists", None, None),
    (
        "goals",
        r"gol(?:e|i|ow|a|ami|ach)?|bram(?:ki|ek|kami|ke)(?! rywal)|trafie\w*",
        r"bramkostrzeln\w*|skuteczn\w* (?:napastnik|pod bramka)\w*|strzela\w* (?:duzo|sporo|wiele|regularnie)(?: gol\w*| bram\w*)?",
        None,
    ),
    ("a12", r"asyst(?:y|a|ami|ach|e)?|ostatni\w* podan\w*", r"asystuj\w*", None),
    (
        "conv",
        r"skutecznosc\w* (?:strzal\w*|wykonczen\w*|strzeleck\w*)|konwersj\w*",
        r"(?:dobr\w* |swietn\w* )?wykonczeni\w*",
        None,
    ),
    ("sot", r"celn\w* (?:strzal\w*|uderzen\w*)|strzal\w* celn\w*", None, "conv"),
    (
        "shots",
        r"strzal\w*|uderze\w*",
        r"(?:czesto|duzo) strzela\w*|strzela\w* czesto|uderza\w*",
        None,
    ),
    (
        "box",
        r"kontakt\w* w polu(?: karnym)?(?: rywala)?|wejsc\w* w pole(?: karne)?",
        r"(?:wchodzi|obecn\w*|aktywn\w*|gra)\w* w (?:polu|pole)(?: karn\w*)?",
        None,
    ),
    (
        "bcc",
        r"(?:wykreowan\w* |stworzon\w* )setk\w*|duz\w* szans\w* (?:wykreowan|stworzon)\w*",
        None,
        None,
    ),
    (
        "chances",
        r"(?:wykreowan\w* |stworzon\w* |kreowan\w* )?(?:szans\w*(?! gr)|okazj\w*(?! cen))|kluczow\w* podan\w*|podan\w* kluczow\w*",
        r"kreatywn\w*|kreuj\w*|kreowani\w*|wizj\w*|kreator\w*",
        None,
    ),
    (
        "f3",
        r"(?:podan\w* )?(?:w|do) (?:ostatni\w* |trzeci\w* )?(?:tercj\w*|strefy|strefe)(?: ataku)?|podan\w* (?:progresywn\w*|do przodu)|progresywn\w* podan\w*",
        r"gra\w* do przodu|wyprowadza\w*(?: pilk\w*)?|(?:dobr\w* |swietn\w* )?wyprowadzeni\w* pilki|rozgrywajac\w*",
        None,
    ),
    ("longp", r"celnosc\w* dlugi\w* podan\w*", None, None),
    (
        "long",
        r"(?:celn\w* )?(?:dlugi\w*|przerzut\w*)(?: podan\w*| pilk\w*)?|przerzut\w*",
        r"przerzuca\w*",
        "longp",
    ),
    ("crossp", r"celnosc\w* dosrodkowa\w*", None, None),
    (
        "cross",
        r"(?:celn\w* )?(?:dosrodkowa\w*|wrzut\w*|centr\w*)",
        r"dosrodkowuj\w*|wrzuca\w*",
        "crossp",
    ),
    (
        "passp",
        r"celnosc\w* podan\w*|(?:procent\w* )?celn\w* podan\w*|dokladnosc\w* podan\w*|podan\w* celn\w*",
        r"dokladn\w*(?: w podaniach| podan\w*)?|(?:dobrze |dobr\w* |swietnie )?gra\w* pilka|(?:dobr\w*|swietn\w*) (?:technik\w*|technicznie|z pilka)|techniczn\w*|z pilka przy nodze|gra\w* nogami|nogami",
        None,
    ),
    ("passes", r"podan\w*", None, "passp"),
    ("dribp", r"skutecznosc\w* drybl\w*|skuteczn\w* drybl\w*", None, None),
    (
        "drib",
        r"(?:udan\w* )?drybling\w*|(?:udan\w* )?pojedynk\w* 1 ?(?:na|v) ?1",
        r"drybl(?:er|uj)\w*|mija\w*(?: rywal\w*| przeciwnik\w*)?|kiwa\w*|jeden na jeden|1 na 1|1v1",
        "dribp",
    ),
    (
        "fouled",
        r"(?:wywalczon\w*|wymuszon\w*) faul\w*|faul\w* na nim",
        r"(?:wywalcza|wymusza)\w* faul\w*",
        None,
    ),
    ("keep", r"kontakt\w* na strate", None, None),
    ("lost", r"strat\w*(?: pilk\w*)?", r"trac\w* pil\w*|gubi\w* pil\w*", None),
    ("recov", r"odzysk\w* pil\w*|odzyskan\w*", r"odzyskuj\w*(?: pilk\w*)?", None),
    ("tack", r"odbior\w*|wslizg\w*", r"odbiera\w*(?: pilk\w*)?|w odbiorze", None),
    ("inter", r"przechwyt\w*", r"przechwytuj\w*|przecina\w*", None),
    ("clear", r"wybic\w*", r"wybija\w*", None),
    ("block", r"blok(?:i|ow|ami|ach)?|zablokowan\w*", r"blokuj\w*", None),
    ("past", r"(?:da\w* sie )?min(?:ac|iec)\w*", r"da\w* sie (?:minac|ogrywac|ograc|mijac)", None),
    ("airp", r"(?:skutecznosc\w* )(?:w powietrzu|glowkow\w*|gry glowa)", None, None),
    (
        "air",
        r"(?:wygran\w* )?(?:pojedynk\w* )?(?:glowkow\w*|powietrzn\w*|w powietrzu|glowk\w*)(?: wygran\w*| pojedynk\w*)*",
        r"gra\w* glowa|dominuj\w* w powietrzu|w powietrzu|glowkuj\w*|glowa",
        "airp",
    ),
    ("ground", r"(?:wygran\w* )?pojedynk\w* na ziemi", None, None),
    (
        "duel",
        r"(?:wygran\w* |skutecznosc\w* )?pojedynk\w*(?: wygran\w*)?",
        r"wygrywa\w* pojedynk\w*|siln\w* fizycznie|fizyczn\w*",
        None,
    ),
    ("foul", r"faul(?:e|i|ow|uje|ami)?\b", r"fauluj\w*", None),
    (
        "card",
        r"(?:zolt\w* )?kart(?:ek|ki|kami|kach)",
        r"lap\w* kart\w*|agresywn\w*|ostr\w* gr\w*",
        None,
    ),
    (
        "savep",
        r"skutecznosc\w* (?:interwencj\w*|obron\w*)|obronion\w* strzal\w*",
        r"(?:dobrze |swietnie )?broni(?:acy)?\b|refleks\w*",
        None,
    ),
    (
        "claims",
        r"wylapan\w* (?:pil\w*|dosrodkowa\w*)|gra\w* na przedpolu",
        r"(?:na|w) przedpolu|wychodzi\w* do (?:pilek|dosrodkowan)",
        None,
    ),
    ("sweep", r"akcj\w* poza polem", r"bramkarz libero|sweeper", None),
    ("touch", r"kontakt\w* z pilka", None, None),
    ("lvl", r"poziom\w*", None, None),
    ("mins", r"minut\w*(?= powyzej| od| min)", None, "share"),
    ("startp", r"(?:wyjsciow\w*|pierwsz\w*) sklad\w*", None, None),
    ("injm", r"(?:mecz\w* )?(?:kontuzj\w*|uraz\w*)", None, None),
    ("caps", r"(?:mecz\w*|wystep\w*) w (?:reprezentacj\w*|kadrze)", None, None),
    (
        "up",
        r"szans\w* na (?:transfer|awans|ruch)(?: w gore)?|(?:silniejsz\w*|lepsz\w*) lig\w*",
        None,
        None,
    ),
    ("gap", r"(?:tansz\w*|cena nizsz\w*) (?:o|niz wynika\w*)", None, None),
    ("q50", r"(?:wzrost\w*|zmian\w*) wartosci", None, None),
    ("height", r"wzrost(?:u|em)?(?! warto| na)", None, None),
    ("age", r"wiek\w*", None, None),
    ("value", r"wartosc\w*|wycen\w*|cen(?:a|ie)|budzet\w*|wart\w*", None, None),
]
SK = {k: (a, b, t) for k, a, b, t in ST}
HI = r"(?:bardzo )?(?:duz\w*|wysok\w*|dobr\w*|mocn\w*|solidn\w*|czest\w*|sporo|wiele|swietn\w*|skuteczn\w*|siln\w*|lubi\w*|potraf\w*|umie\w*|nieprzecietn\w*)"
VERY = r"(?:bardzo \w+|swietn\w*|wybitn\w*|znakomit\w*|genialn\w*|elitarn\w*|fantastyczn\w*|rewelacyjn\w*|najlepsz\w*)"
MOST = r"(?:najwiecej|najczesciej|najwieksz\w*|najwyzsz\w*|najskuteczniejsz\w*)"
LOW = r"(?:mal\w*|niewiel\w*|rzadko|slab\w*|nisk\w*|najmniej|nie|bez)"
NOPE = {
    r"bled(?:y|ow|ami|em|u)?|bezbledn\w*": "błędów (zbyt rzadkie, żeby coś mówiły)",
    r"waleczn\w*|charaktern\w*|charakter\w*|lider\w*|ambitn\w*|mentaln\w*|kapitan\w*|osobowosc\w*": "charakteru",
    r"pensj\w*|zarob\w*|zarabia\w*|placow\w*|tygodniowk\w*": "zarobków",
    r"pressing\w*|presuj\w*|kontrpressing\w*": "pressingu",
    r"jezyk\w*|angielsk\w* mowi\w*": "znajomości języków",
    r"agent\w*|menedzer\w*": "agentów",
    r"klauzul\w*": "klauzul odejścia",
}
LIG = [
    (r"2\.? bundesli\w*|drug\w* bundesli\w*|zweite", 146),
    (r"championship", 48),
    (r"serie b", 86),
    (r"mls", 130),
    (r"super league szwajcar\w*", 69),
    (r"allsvenskan", 67),
    (r"eliteserien", 59),
    (r"hnl", 252),
    (r"ligue 2", 110),
    (r"la ?liga 2|segunda\w*", 140),
    (r"nb ?i|nb 1", 212),
    (r"eredivisi\w*", 57),
    (r"liga portugal|primeira\w*", 61),
    (r"super ?lig(?!a|i|e)", 71),
    (r"jupiler\w*|pro league", 40),
    (r"premier league|premiership angiels\w*", 47),
    (r"la ?liga|primera division", 87),
    (r"serie a", 55),
    (r"ligue 1", 53),
    (r"ekstraklas\w*", 196),
    (r"austriack\w* bundeslig\w*|bundeslig\w* austriack\w*", 38),
    (r"bundeslig\w*", 54),
]
# kraj: rdzen przymiotnika, rdzen osoby, rdzen rzeczownika, liga, nazwa w danych
KR = [
    ("szwedzk", "szwed(?:a|ow|zi|em)?", "szwec", 67, "Sweden"),
    ("norwesk", "norweg\\w*|norwedzy", "norweg|norwegi", 59, "Norway"),
    ("dunsk", "dunczy\\w+", "dani[aieą]", 46, "Denmark"),
    ("czesk", "czech(?:a|ow|em)?|czesi", "czech(?:y|ach)?", 122, "Czechia"),
    ("austriack", "austria[ck]\\w*", "austri[aie]", 38, "Austria"),
    ("szwajcarsk", "szwajcar\\w{0,2}", "szwajcari", 69, "Switzerland"),
    ("chorwack", "chorwat\\w*|chorwaci", "chorwacj", 252, "Croatia"),
    ("rumunsk", "rumun(?:a|ow|em)?|rumuni", "rumuni[aieą]", 189, "Romania"),
    ("wegiersk", "wegr[az]\\w*|wegier\\b|wegrow", "wegr(?:y|zech)|wegier", 212, "Hungary"),
    ("serbsk", "serb(?:a|ow|em)?|serbowie", "serbi[aieą]", 182, "Serbia"),
    ("cypryjsk", "cypryjczy\\w+", "cyp(?:r|rze|ru)", 136, "Cyprus"),
    ("belgijsk", "belg(?:a|ow|iem)?|belgowie", "belgi[aieą]", 40, "Belgium"),
    ("holendersk", "holend(?:er|r)\\w*(?<!sk)", "holandi|niderland", 57, "Netherlands"),
    ("portugalsk", "portugalczy\\w+", "portugali", 61, "Portugal"),
    ("turec", "tur(?:ek|ka|kow|cy)", "turcj", 71, "Türkiye"),
    ("greck", "grek\\w*|grecy", "grecj", 135, "Greece"),
    ("szkock", "szkot\\w*|szkoci", "szkocj", 64, "Scotland"),
    ("amerykansk", "amerykani\\w+", "usa|stan\\w* zjednoczon\\w*", 130, "USA"),
    ("polsk", "pola(?:k|ka|kow|cy|kiem)|rodzim\\w*", "polsce|polska|polski", 196, "Poland"),
    ("niemieck", "niem(?:iec|ca|cow|cy)\\b", "niemcz|niemiec(?=ki)", 146, "Germany"),
    ("hiszpansk", "hiszpan(?:a|ow|em|ie)?", "hiszpani", 140, "Spain"),
    ("wlosk", "wloch(?:a|ow|em)?", "wlosz", 86, "Italy"),
    ("francusk", "francuz\\w*|francuzi", "francj", 110, "France"),
    ("angielsk", "anglik\\w*|anglicy", "angli[aieą]", 48, "England"),
    ("brazylijsk", "brazylijczy\\w+", "brazyli", None, "Brazil"),
    ("argentynsk", "argentynczy\\w+", "argentyn", None, "Argentina"),
    ("ukrainsk", "ukrain(?:iec|ca|cow|cy)", "ukrain[aieą]", None, "Ukraine"),
    ("slowack", "slowa(?:k|ka|kow|cy)", "slowacj", None, "Slovakia"),
    ("slowensk", "slowen(?:iec|ca|cow|cy)", "sloweni[aieą]", None, "Slovenia"),
    ("bosniack|bosnijsk", "bosnia[kc]\\w*", "bosni[aieą]", None, "Bosnia and Herzegovina"),
    ("japonsk", "japonczy\\w+", "japoni", None, "Japan"),
    ("nigeryjsk", "nigeryjczy\\w+", "nigeri", None, "Nigeria"),
    ("senegalsk", "senegalczy\\w+", "senegal", None, "Senegal"),
    ("ghansk", "ghanczy\\w+", "ghan", None, "Ghana"),
    ("finsk", "fin(?:a|ow|owie)?", "finlandi", None, "Finland"),
    ("islandzk", "islandczy\\w+", "islandi", None, "Iceland"),
    ("irlandzk", "irlandczy\\w+", "irlandi", None, "Ireland"),
    ("gruzinsk", "gruzin\\w*", "gruzj", None, "Georgia"),
    ("kolumbijsk", "kolumbijczy\\w+", "kolumbi", None, "Colombia"),
    ("urugwajsk", "urugwajczy\\w+", "urugwaj", None, "Uruguay"),
    ("marokansk", "marokanczy\\w+", "marok", None, "Morocco"),
    ("albansk", "alban(?:czy\\w+)", "albani", None, "Albania"),
    ("bulgarsk", "bulgar(?:a|ow|zy)?", "bulgari", None, "Bulgaria"),
    ("kosowsk|kosowarsk", "kosowian\\w*|kosowar\\w*", "kosow", None, "Kosovo"),
    ("walijsk", "walijczy\\w+", "wali[aieą]", None, "Wales"),
    ("kanadyjsk(?!\\w* klas)", "kanadyjczy\\w+", "kanad[aeyz]", None, "Canada"),
    ("australijsk", "australijczy\\w+", "australi", None, "Australia"),
    ("macedonsk", "macedonczy\\w+", "macedoni", None, "North Macedonia"),
    ("czarnogorsk", "czarnogorc\\w+|czarnogorzec", "czarnogor", None, "Montenegro"),
]
REGX = [
    (r"skandynaw\w*|nordyck\w*", "skandynawia"),
    (r"balkan\w*|balkansk\w*|bylej jugoslawii", "balkany"),
    (r"afryk\w*|afrykansk\w*", "afryka"),
    (r"ameryk\w* poludniow\w*|poludniowoamerykan\w*|latynos\w*", "ameryka_pld"),
    (r"polwys\w* iberyjsk\w*|iberyjsk\w*", "polwysep"),
    (r"benelux\w*", "benelux"),
    (r"niemieckojezyczn\w*", "niemieckojezyczne"),
    (r"azj\w*|azjat\w*", "azja"),
]
CLUBX = {
    r"lech(?:a|owi|em)?(?: poznan\w*)?": "Lech Poznań",
    r"legi[aięo]\w?(?: warszaw\w*)?": "Legia Warszawa",
    r"rak(?:ow|owa|owie)(?: czestochow\w*)?": "Raków Częstochowa",
    r"widzew\w*(?: lodz\w*)?": "Widzew Łódź",
    r"jagielloni\w*(?: bialyst\w*)?|jag(?:a|i|e)\b": "Jagiellonia Białystok",
    r"pogon(?:i|ia)?(?: szczecin\w*)?": "Pogoń Szczecin",
    r"gornik\w*(?: zabrz\w*)?": "Górnik Zabrze",
    r"cracovi\w*": "Cracovia",
    r"koron(?:a|y|ie|e)(?: kielc\w*)?": "Korona Kielce",
    r"motor(?:u|ze|owi)?(?: lublin\w*)?": "Motor Lublin",
    r"piast\w{0,2}(?: gliwic\w*)?": "Piast Gliwice",
    r"radomiak\w*(?: radom\w*)?": "Radomiak Radom",
    r"slask\w{0,2}(?: wroclaw\w*)?": "Śląsk Wrocław",
    r"zaglebi\w*(?: lubin\w*)?": "Zagłębie Lubin",
    r"wisl\w* krak\w*": "Wisła Kraków",
    r"wisl\w* ploc\w*|wisl\w* plock\w*": "Wisła Płock",
    r"wieczyst\w*(?: krak\w*)?": "Wieczysta Kraków",
    r"gks\w*(?: katowic\w*)?|katowic\w*": "GKS Katowice",
}
L_ = r"(?:lew(?!onoz)\w*)"
P_ = r"(?:praw(?!onoz)\w*)"
PX = [
    (rf"{L_} (?:boczn\w* )?obron\w*", ["LO", "LW"]),
    (rf"{P_} (?:boczn\w* )?obron\w*", ["PO", "PW"]),
    (rf"{L_} wahadl\w*|{L_} pomocnik\w*", ["LW", "LO"]),
    (rf"{P_} wahadl\w*|{P_} pomocnik\w*", ["PW", "PO"]),
    (r"(?:srodkow\w*|central\w*) obron\w*|stoper\w*|obronc\w* srodkow\w*", ["SO"]),
    (r"(?:boczn\w* |bok\w* )?obronc\w* (?:na )?(?:obie|obu|dwie) stron\w*", ["LO", "PO"]),
    (r"boczn\w* obron\w*|obronc\w* boczn\w*", ["LO", "PO", "LW", "PW"]),
    (r"wahadlow\w*|wahadl\w*", ["LW", "PW"]),
    (rf"{L_} skrzydl\w*|skrzydl\w* lew(?!onoz)\w*", ["LS"]),
    (rf"{P_} skrzydl\w*|skrzydl\w* praw(?!onoz)\w*", ["PS"]),
    (r"skrzydl\w*", ["LS", "PS"]),
    (
        r"defensywn\w* pomoc\w*|pomocni\w* defensywn\w*|szostk\w*|(?:pozycj\w*|numer\w*|nr) 6\b",
        ["DP", "SP", "@odb"],
    ),
    (
        r"ofensywn\w* pomoc\w*|pomocni\w* ofensywn\w*|dziesiatk\w*|rozgrywajac\w* za napastnik\w*|(?:pozycj\w*|numer\w*|nr)? ?\b10(?= (?:lub|albo|i|z|,)|$| $)",
        ["OP"],
    ),
    (r"(?:srodkow\w*|central\w*) pomoc\w*|osemk\w*|(?:pozycj\w*|numer\w*|nr) 8\b", ["SP", "DP"]),
    (r"pomocnik\w*", ["DP", "SP", "OP"]),
    (r"falszyw\w* dziewiatk\w*|falszyw\w* 9", ["N", "@lacz"]),
    (r"(?:srodkow\w* )?napastni\w*|dziewiatk\w*|snajper\w*|(?:pozycj\w*|numer\w*|nr) 9\b", ["N"]),
    (r"atak(?:u|iem)?|szpic\w*", ["N"]),
    (r"srod\w* pola|srod\w* pomoc\w*|pomoc(?:y|e)?", ["DP", "SP"]),
    (r"srod\w* obron\w*", ["SO"]),
    (r"bramkarz\w*|golkiper\w*|bramkarsk\w*|bramk(?:e|a)", ["BR"]),
    (r"obronc\w*|obron(?:a|y|e|ie)", ["SO", "LO", "PO", "LW", "PW"]),
]
RX = [
    (
        r"(?:gra\w* |dobr\w* )*(?:tylem do bramki|plecami do bramki)|wiez\w*|target ?man|odgryw\w*|utrzym\w* pilk\w*",
        "wieza",
    ),
    (r"lis\w* pola karnego|egzekutor\w*|killer\w*", "egz"),
    (r"lacznik\w*|schodz\w* po pilke", "lacz"),
    (r"doskakuj\w*|agresywn\w* stoper\w*", "dosk"),
    (r"boczn\w* ofensywn\w*", "bofen"),
]
N = r"\d+(?:[.,]\d+)?"
num = lambda x: float(x.replace(",", "."))
LE = r"nie (?:wiecej|starsz\w*|drozsz\w*|wyzsz\w*) niz|(?:mlodsz\w*|tansz\w*|mniej|nizsz\w*|krocej) niz|co najwyzej|najwyzej|maksymaln\w*|maks\w*|max\w*|ponizej|przed|pod|do|<=?"
GE = r"nie (?:mniej|mlodsz\w*|tansz\w*|nizsz\w*) niz|(?:starsz\w*|drozsz\w*|wiecej|wyzsz\w*|lepsz\w*|dluzej) niz|co najmniej|przynajmniej|minimaln\w*|minimum|min|powyzej|ponad|od|>=?|na poziomie(?: co najmniej)?|srednio|z|wart\w*"
AB = r"okolo|ok|mniej wiecej|blisko|circa|~"
U = r"(?P<{n}>percentyl\w*|procent\w*|proc\b|%|mln\b|milion\w*|m€|tys\w*|tysiec\w*|tysiac\w*|k\b|cm\b|metr\w*|m\b(?= wzrost)|lat(?:ek|ka|kow)?\b|lata\b|rok\w*|roczni\w*|r\.?z\b|minut\w*|spotka\w*|wystep\w*|mecz\w*)?"
QR = C_(
    rf' (?:(?P<op>{LE}|{GE}|{AB}|miedzy|top|najlepsz\w*) )*?(?:(?P<op2>{LE}|{GE}|{AB}|miedzy|top|najlepsz\w*) ?)?(?P<a>{N}) ?-?(?:go |tego |ego |ech )?{U.format(n="u")}(?: (?:€|euro|eur)\b)?(?: ?(?:-|–|do|a|i) ?(?P<b>{N}) ?{U.format(n="v")}(?: (?:€|euro|eur)\b)?)?(?=[ ,]|$)'
)
STOP = r"sam|sama|sobie|siebie|sytuacj\w*|lacznie|razem|najlepiej|wejsciu|wsrod|zawodnic\w*|wzrosci\w*|razy|raz|jak|juz|zaraz|gry|gore|gora|rowniez|kreuj\w*|wygryw\w*|przeboj\w*|jeszcze|kraju|plus|spelnia\w*|warunk\w*|chodzi|mu|mi|sie|bedzie|bylby|bylo|nam|cos|stan|liczac\w*|spokojn\w*|uwag\w*|wieksz\w*|najwieksz\w*|srod\w*|zagra\w*|wejdzie|wejsc\w*|od razu|razu|chce\w*|chcial\w*|mial\w*|wiek\w*|wzrost\w*|liczb\w*|znajdz\w*|pokaz\w*|szuka\w*|szukam\w*|potrzebuj\w*|daj|mi|mnie|kogos|ktos|ktoregos|jakis\w*|jakiegos|jakiej\w*|ktor\w*|ma|maja|majac\w*|miec|i|oraz|z|ze|w|we|na|do|od|o|co|sie|jest|sa|gracz\w*|pilkarz\w*|zawodnik\w*|poziomie|sezon\w*|srednio|strzela\w*|notuj\w*|lig\w*|rok\w*|lat\w*|zycia|dla|kto|ale|tez|takze|bardzo|dobr\w*|dobrze|moze|mogl\w*|byc|gra\w*|graj\w*|euro|eur|mecz\w*|90|minut\w*|jakims|tam|tak\w*|lub|albo|czy|a|nie|niz|przy|pod|po|jako|nad|wzgledem|wartosc\w*|wart\w*|stron\w*|jego|ich|nasz\w*|klub\w*|teraz|obecnie|tylko|najlepiej|najchetniej|musi|powinien|zeby|aby|by|prosze|typ\w*|profil\w*|pozycj\w*|min|max|duzo|sporo|czesto|pilka|pilki|pilke|europ\w*|najlepsz\w*|swietn\w*|ciekaw\w*|fajn\w*|umie\w*|potrafi\w*|regularnie|wiecej|mniej|kazd\w*|skuteczn\w*|skutecznosc\w*|wygran\w*|udan\w*|celn\w*|srodkow\w*|to|ten|te|tym|ostatni\w*|miesiac\w*|miesiec\w*|solidn\w*|siln\w*|mocn\w*|wysok\w*"
VOC = "napastnik skrzydlowy stoper obronca pomocnik bramkarz wahadlowy asysty dosrodkowania przechwyty odbiory drybling lewonozny prawonozny obunozny ekstraklasa eredivisie allsvenskan eliteserien championship milion percentyl kontrakt powietrzu podania strzaly wykreowane szanse reprezentant doswiadczony mlodziezowiec defensywny ofensywny srodkowy szwecja norwegia portugalia holandia chorwacja hiszpania brazylijczyk portugalczyk".split()


def clean(q):
    s = " " + nz(q) + " "
    s = re.sub(r"(?<=\d)[.,](?=\d)", "§", s)
    s = re.sub(r'[„”"()?!:;]|\.(?!\d)', " ", s)
    s = s.replace(",", " , ").replace("§", ".").replace("exg", "xg").replace("—", "-")
    s = re.sub(r"\bpol (?:miliona|mln)\b", "500 tys", s)
    s = re.sub(r"\bpoltora (?:miliona|mln)\b", "1.5 mln", s)
    s = re.sub(
        r"(?<!\d )(?<!\d)\b(do|za|od|powyzej|ponizej|okolo|max) (miliona|milion)\b", r"\1 1 mln", s
    )
    s = re.sub(r"(\d+) ?cm ?\+", r"min \1 cm", s)
    s = re.sub(r"(\d+) ?\+(?! ?a)", r"min \1", s)
    s = re.sub(r"(\d+ lat\w*) (?:plus|i wiecej|wzwyz)", r"min \1", s)
    s = re.sub(r"(\d+) (?:i wiecej|lub wiecej|plus)", r"min \1", s)
    for a, b in EN:
        s = re.sub(rf"\b(?:{a})\b", b, s)
    s = re.sub(r"\b(" + "|".join(NUM_) + r")\b(?! na jeden)", lambda m: str(NUM_[m[1]]), s)
    return re.sub(r"\s+", " ", s) + " "


def parse(q, D, fix=True):
    """zwraca dict(conds, sort, similar, words, nope, fixed, notes)"""
    s = s0_ = clean(q)
    C = []
    nope = []
    notes = []
    out = dict(sort=None, similar=None, fixed=[])
    last = [None]

    def cut(m, k=0):
        nonlocal s
        a, b = m.span(k)
        s = s[:a] + " " + "\x01" * max(b - a - 1, 1) + " " + s[b:]

    def take(rx, fn=None):
        nonlocal s
        m = re.search(rf"(?<=[ ,])(?:{rx})(?=[ ,]|$)", s)
        if not m:
            return None
        r = fn(m) if fn else None
        if r is False:
            return None
        a, b = m.span()
        s = s[:a] + "\x01" * (b - a) + s[b:]
        return m

    def add(f, **k):
        for c in C:
            if (
                c["f"] == f and f in F and c.get("m", "v") == k.get("m", "v")
            ):  # druga granica tego samego pola
                for z in ("lo", "hi"):
                    if z in k and c.get(z) is None:
                        c[z] = k[z]
                return
            if (
                c["f"] == f
                and "in" in k
                and not c.get("extra")
                and bool(c.get("no")) == bool(k.get("no"))
            ):
                c["in"] = list(dict.fromkeys(c["in"] + k["in"]))
                return
        C.append(dict(f=f, **k))

    # motoryka: oficjalne dane tylko dla Ekstraklasy 2025/26
    def mot(k, **z):
        add(k, **z)
        t = "Dane o szybkości i bieganiu znamy tylko dla graczy, którzy byli w Ekstraklasie w sezonie 2025/26"
        if t not in notes:
            notes.append(t)

    take(
        rf"(?:{GE} )?(?P<x>[23]\d(?:[.,]\d+)?) ?km(?: ?/? ?h| na godzine)?(?: predkosci\w*)?",
        lambda m: mot("speed", lo=num(m["x"])),
    )
    take(r"najszybsz\w*", lambda m: (mot("speed", lo=30), out.update(sort=("speed", -1))) and None)
    take(
        r"(?:bardzo |mega )?(?:szybk\w*(?! (?:rozw|podan))|predkosc\w*|motoryk\w*)",
        lambda m: mot("speed", m="p", lo=75),
    )
    take(
        r"(?:bardzo )?(?:sprinter\w*|dynamiczn\w*|duzo sprint\w*)",
        lambda m: mot("spr", m="p", lo=75),
    )
    take(
        r"(?:bardzo |duzo )?(?:wytrzymal\w*|wybiegan\w*|biega\w*(?: duzo)?)",
        lambda m: mot("km", m="p", lo=75),
    )
    for rx, t in NOPE.items():
        while take(rx, lambda m: nope.append(t) if t not in nope else None):
            pass

    # --- podobny do X
    def sim(m):
        w = [x for x in m["n"].split() if x not in ("ale", "tylko", "i", "z", "do", "lub")]
        best = None
        for i, t in enumerate(D.txt):
            nm = nz(D.P[i]["name"]).split()
            k = sum(
                any(
                    y == x
                    or (
                        len(x) >= 4
                        and len(y) >= 4
                        and y[: max(4, len(x) - 3)] == x[: max(4, len(x) - 3)]
                        and abs(len(x) - len(y)) <= 3
                    )
                    for y in nm
                )
                for x in w
            )
            if k:
                z = (k, D.P[i]["ek"], D.P[i]["value"] or 0)
                if best is None or z > best[0]:
                    best = (z, i)
        if not best:
            return False
        out["similar"] = D.P[best[1]]["id"]

    m = take(
        r"(?:(?:podobn\w*|zblizon\w*) (?:stylem )?(?:do|jak)|w stylu|w typie|typu|nastepc\w*|zastepc\w*|zastap\w*|zamiennik\w*(?: dla)?|jak) (?P<n>[a-z\-]{3,}(?: (?!ale|tylko|do |z |ze |w |na |i |lub |mlod|tan|star|wyz)[a-z\-]{4,})?)",
        sim,
    ) or (
        take(
            r"(?:(?:podobn\w*|zblizon\w*) (?:do|jak)|w stylu|w typie|typu|nastepc\w*|zastepc\w*|zastap\w*|jak) (?P<n>[a-z\-]{3,})",
            sim,
        )
    )
    if out["similar"]:
        r = D.P[D.ix[out["similar"]]]
        if re.search(r" mlodsz\w*(?! niz)", s):
            take(r"(?:ale |tylko )?mlodsz\w*")
            add("age", hi=math.floor(r["age"]) - 1)
        if re.search(r" (?:tansz\w*)(?! niz)", s) and r["value"]:
            take(r"(?:ale |tylko )?tansz\w*")
            add("value", hi=max(math.floor(r["value"] * 0.95 / 5e4) * 5e4, 2.5e4))
        if re.search(r" starsz\w*(?! niz)", s):
            take(r"(?:ale |tylko )?starsz\w*")
            add("age", lo=math.floor(r["age"]) + 1)
        if re.search(r" wyzsz\w*(?! niz)", s) and D.D[D.ix[out["similar"]]].get("height"):
            take(r"(?:ale |tylko )?wyzsz\w*")
            add("height", lo=D.D[D.ix[out["similar"]]]["height"] + 1)
    # --- szansa gry w Ekstraklasie, zasieg
    take(
        r"(?:ma |maj\w* |z |realn\w* |duz\w* )*(?:szans\w*|poradz\w*|gotow\w*|nadaj\w*|nada\w*|pasuj\w*)(?: \w+){0,4} (?:ekstraklas\w*|polsce|naszej lidze)",
        lambda m: add("ppl", lo=0.6) or notes.append("„szansa na grę” to co najmniej 60% w modelu"),
    )
    take(
        r"w zasiegu ekstraklas\w*|(?:realn\w*|stac) (?:dla|nas) ekstraklas\w*",
        lambda m: add("zas", lo=20),
    )
    take(r"(?:na |o )?poziom\w* ekstraklas\w*", lambda m: add("ppl", lo=0.5))
    take(
        r"(?:gra\w* |graj\w* |wystepuj\w* )?(?:za granica|z zagranicy|zagraniczn\w*|poza (?:polska|krajem|ekstraklasa))",
        lambda m: add("lig", **{"in": [196]}, no=True),
    )
    # --- ligi, kraje, regiony, kluby
    NG = r"(?:(?P<neg>nie|oprocz|poza|bez|spoza)(?: jest| gra\w*| z| ze| w| tych)* )?(?:(?:z|ze|w|we|gra\w* w|na|do) )?(?:(?:lig\w*|lidz\w*|najwyzsz\w*) )*"
    for rx, i in LIG:
        while take(
            NG + rf"(?:{rx})(?: (?:lig|lidz)\w*)?",
            lambda m: add("lig", **{"in": [i]}, **({"no": True} if m["neg"] else {})),
        ):
            pass
    adj = "|".join(f"(?:{a})\\w*" for a, *_ in KR)
    J = r"(?: ?,)? ?(?:lub|albo|i|oraz|czy)? ?"

    def ligs(m):
        for w in re.split(r"[ ,]+", m[0]):
            for a, _, _, i, n in KR:
                if re.match(rf"(?:{a})", w):
                    if i:
                        add("lig", **{"in": [i]}, **({"no": True} if m["neg"] else {}))
                    else:
                        add("nat", **{"in": [n]})
                        notes.append(
                            f"Nie mamy ligi z kraju {NATPL.get(n,n)}, więc szukam po narodowości"
                        )

    while take(
        rf"(?:(?P<neg>nie|oprocz|poza) )?(?:(?:z|ze|w) )?(?:lig|lidz)\w* (?:{adj})(?:{J}(?:{adj}))*",
        ligs,
    ) or take(
        rf"(?:(?P<neg>nie|oprocz|poza) )?(?:(?:z|ze|w) )?(?:{adj})(?:{J}(?:{adj}))* (?:lig|lidz)\w*",
        ligs,
    ):
        pass
    for rx, k in REGX:
        take(
            rf"(?:(?P<neg>nie|spoza|poza|oprocz)(?: z| ze)? )?(?:z |ze )?(?:{rx})",
            lambda m: add("reg", **{"in": [k]}, **({"no": True} if m["neg"] else {})),
        )
    take(
        r"(?:(?P<neg>spoza|bez|nie)(?: z| ze)? )?(?:(?:z|ze) )?(?:(?:paszport\w*|obywatel\w*|kraj\w*) )?(?:unii(?: europejsk\w*)?|ue|unijn\w*(?: paszport\w*)?)",
        lambda m: add("eu", **({"no": True} if m["neg"] else {})),
    )
    for a, o, r, i, n in KR:
        while take(
            rf"(?:(?P<neg>nie|oprocz|poza|spoza)(?: z| ze)? )?(?:z|ze|w|we) (?:{r}|{o})\w{{0,3}}",
            lambda m: add("kraj", **{"in": [n]}, **({"no": True} if m["neg"] else {})),
        ):
            pass
        while take(
            rf"(?:(?P<neg>nie|oprocz|poza) )?(?:{o})",
            lambda m: add("nat", **{"in": [n]}, **({"no": True} if m["neg"] else {})),
        ):
            pass
        while take(
            rf"(?:(?P<neg>nie|oprocz|poza|spoza)(?: z| ze)? )?(?:(?:z|ze|w|we) )?(?:{r})\w{{0,3}}",
            lambda m: add("kraj", **{"in": [n]}, **({"no": True} if m["neg"] else {})),
        ):
            pass
        take(rf"(?:{a})\w*", lambda m: add("nat", **{"in": [n]}))
    l1 = next((c for c in C if c["f"] == "lig" and not c.get("no")), None)
    k1 = next((c for c in C if c["f"] == "kraj" and not c.get("no")), None)
    if l1 and k1 and re.search(r" (?:lub|albo) (?:z |ze )?[a-z\d]", s0_):
        C.remove(l1)
        C.remove(k1)
        C.append(dict(f="any", of=[l1, k1]))
    k1 = next((c for c in C if c["f"] == "kraj"), None)
    k2 = next((c for c in C if c["f"] == "nat"), None)
    if (
        k1
        and k2
        and bool(k1.get("no")) == bool(k2.get("no"))
        and re.search(r" (?:z|ze) (?:\w+ ?,? ?(?:i|lub|albo|oraz)? ?)+", clean(q))
        and not re.search(r"(?:czyk|czycy|iec|cy|zi)\b", clean(q))
    ):
        k1["in"] += k2["in"]
        C.remove(k2)

    # --- kontrakt
    def con(m):
        mo = {
            "styczn": 1,
            "lut": 2,
            "marc": 3,
            "kwie": 4,
            "maj": 5,
            "czerw": 6,
            "lip": 7,
            "sierp": 8,
            "wrze": 9,
            "paz": 10,
            "listop": 11,
            "grud": 12,
        }
        x = next((v for k, v in mo.items() if (m["m"] or "").startswith(k)), None)
        d = int(m["y"]) * 100 + (x or 12)
        long = m["g"] is not None
        add("contract", **({"lo": d if x else int(m["y"]) * 100 + 1} if long else {"hi": d}))

    take(
        r"(?:(?:z|ma|maja) )?(?:umow\w*|kontrakt\w*)(?: (?:wazn\w*|wygasa\w*|wygasajac\w*|konczy sie|konczac\w* sie|sie konczy|obowiazujac\w*))*(?P<g> (?:co najmniej|minimum|min|dluzej niz)(?: do)?| od)?(?: (?:do|w|najpozniej do|po|przed))*(?: konca)? ?(?P<m>[a-z]{3,})? ?(?P<y>20[23]\d)(?: rok\w*)?",
        con,
    )
    take(
        r"(?:(?:z|konczac\w*|wygasajac\w*|krotk\w*) )+(?:sie )?(?:umow\w*|kontrakt\w*)|koncz\w* (?:sie |mu |im )*(?:umow\w*|kontrakt\w*)|(?:umow\w*|kontrakt\w*) (?:sie )?koncz\w*(?: sie)?|bez kontraktu|za darmo|woln\w* agent\w*",
        lambda m: add("contract", hi=CZ.KONM),
    )
    take(r"u-?(?P<n>1[6-9]|2\d)", lambda m: add("age", hi=int(m["n"]), strict=True))
    # --- liczby z jednostkami
    stat = lambda t, rev=False: _near(t, rev)

    def _near(t, rev):
        best = None
        for k, (a, b, tw) in SK.items():
            for m in re.finditer(rf'(?<=[ ])(?:{a}{"|"+b if b else ""})(?=[ ,]|$)', t):
                dist = (len(t) - m.end()) if rev else m.start()
                z = (dist, -(m.end() - m.start()))
                if best is None or z < best[0]:
                    best = (z, k, m.span())
        return best

    GOAL = ("goals", "a12", "ga12")
    pos0 = 0
    s0 = s
    seen = []
    while True:
        m = QR.search(s, pos0)
        if not m:
            break
        op = (m["op2"] or m["op"] or "").strip()
        u, v = m["u"] or "", m["v"] or ""
        a = num(m["a"])
        b = num(m["b"]) if m["b"] else None
        A, B = m.span()
        # "4 gole i 4 asysty" to dwie liczby, a "od 20 do 24" jeden zakres
        if b is not None and (
            re.match(rf".* i ?{N}", s[A:B]) and not re.search(r"miedzy|od", s[A:B])
        ):
            cutp = s.rfind(" i ", A, B)
            sub = QR.match(s[:cutp] + " ", A)
            m2 = sub or m
            b = None
            v = ""
            B = cutp
        # "do 27 lat do 700 tys" to dwa osobne limity; tak samo liczby w roznych jednostkach
        fam = lambda x: (
            "e" if re.match(r"mln|mil|m€|tys|k$", x) else "l" if re.match(r"lat|rok", x) else x[:3]
        )
        if b is not None and (
            (re.fullmatch(LE, op) and re.search(r" do $", s[A : m.start("b")]))
            or (u and v and fam(u) != fam(v))
        ):
            k_ = re.search(r" ?(?:-|–|do|a|i)? ?$", s[A : m.start("b")])
            cutp = A + k_.start()
            m2 = QR.match(s[:cutp] + " ", A)
            if m2:
                b = None
                v = ""
                B = cutp
                u = m2["u"] or ""
        t = (
            "le"
            if re.fullmatch(LE, op)
            else "ab" if re.fullmatch(AB, op) else "top" if re.match(r"top|najlepsz", op) else "ge"
        )
        strict = bool(re.match(r"ponizej|mlodsz|przed|mniej|tansz|<$", op))
        u = u or v if b is not None else u

        def bounds(a, b, w=0.1):
            if b is not None:
                return dict(lo=min(a, b), hi=max(a, b))
            if t == "ab":
                return dict(lo=a * (1 - w), hi=a * (1 + w))
            return dict(hi=a) if t == "le" else dict(lo=a)

        done = False
        rest = s[B:]
        nx = re.search(rf" , |{N}|\x01", rest)
        fw = rest[: nx.start() if nx else None] + " "
        pre = s[:A]
        pv = max([x.end() for x in re.finditer(rf" , |{N}|\x01", pre)] + [0])
        bw = " " + pre[pv:] + " "
        if re.match(r"lat|rok|roczni|r\.?z", u) or (
            not u and re.search(r"wiek\w*(?: \w+)? ?$", bw)
        ):
            if re.match(r"roczni", u) or (a > 1980 and a < 2015):
                y = CZ.NOW.year - a
                add("age", lo=y - 1, hi=y)
                done = True
            elif 14 < a < 46:
                r = bounds(a, b, 0.04)
                r = {k: round(x) for k, x in r.items()}
                add("age", **r, **({"strict": True} if strict and b is None else {}))
                done = True
                fz = re.match(r" (?:zycia|wieku)", fw)
                B += fz.end() if fz else 0
        elif re.match(r"mln|mil|m€|tys|k$", u):
            mu = lambda x: 1e6 if x[0] == "m" else 1e3
            if b is not None:
                x, y = a * mu(m["u"] or v), b * mu(v or u)
                add("value", lo=min(x, y), hi=max(x, y))
            else:
                t = "le" if not op or op == "z" or re.match(r"wart", op) else t
                r = bounds(a * mu(u), None, 0.25)
                add("value", **r)
            done = True
        elif (
            u in ("cm",)
            or re.match(r"metr|m$", u)
            or (150 < a <= 215 and not u and re.search(r"wzrost", bw + fw))
            or (1.5 < a < 2.2 and re.search(r"wzrost", bw + fw))
        ):
            f = 100 if a < 3 else 1
            add("height", **{k: round(x * f) for k, x in bounds(a, b, 0.015).items()})
            done = True
            fz = re.match(r" (?:wzrostu)", fw)
            B += fz.end() if fz else 0
        elif re.match(r"minut", u):
            fz = re.match(r" (?:na|w) mecz\w*", fw)
            r = bounds(a, b)
            if not fz:
                add("mins", **r)
                done = True
        elif re.match(r"spotka|wystep|mecz", u):
            notes.append("liczbę występów zamieniono na minuty")
            add("mins", **{k: x * 70 for k, x in bounds(a, b).items()})
            done = True
        if not done:
            f, k = _near(fw, False), _near(bw, True)
            pcg = bool(re.match(r"%|proc", u))
            pr = re.match(r"percent", u)
            c = None
            if f and k:
                fd, kd = f[0][0], k[0][0]
                if k[1] in ("height", "age", "value", "lvl", "mins") and kd > 14:
                    k = None
                c = (
                    ("f", f)
                    if not k
                    or fd
                    <= kd
                    + (
                        6
                        if not re.search(r"(?:od|powyzej|na poziomie|min|do|ponizej) *$", bw)
                        else 0
                    )
                    and not (kd <= 2 and fd > 2 and (op or pcg))
                    else ("k", k)
                )
            elif f:
                c = ("f", f)
            elif k:
                c = ("k", k)
            if c and c[1][0][0] > 34:
                c = None
            key = None
            if c:
                key = c[1][1]
            elif pcg and re.search(r"skuteczn\w* *$|skutecznosc\w*", bw):
                key = "#"
            if key is None and pcg and re.search(r"szans", bw + fw):
                key = "ppl"
            if key is None and not u and t == "le" and 15 < a < 41 and not c:
                add("age", hi=a, **({"strict": True} if strict else {}))
                key = "-"
            if key and key != "-":
                a0, a1 = (
                    (B + c[1][2][0], B + c[1][2][1])
                    if c and c[0] == "f"
                    else (pv - 1 + c[1][2][0], pv - 1 + c[1][2][1]) if c else (A, A)
                )
                seg = s[(a1 if c and c[0] == "f" else B) :][:26]
                if key == "#":
                    key = next(
                        (SK[z["f"]][2] for z in C[::-1] if z["f"] in SK and SK[z["f"]][2]), None
                    ) or next(
                        (
                            tw
                            for kk, (x, y, tw) in SK.items()
                            if tw and re.search(rf' (?:{x}{"|"+y if y else ""})(?= )', s)
                        ),
                        "duel",
                    )
                    a0 = a1 = A
                if t == "top":
                    add(key, m="p", lo=100 - a)
                elif pr:
                    add(key, **({"m": "p"} if key in D.Q else {}), **bounds(a, b))
                else:
                    if pcg and SK.get(key, (0, 0, 0))[2]:
                        key = SK[key][2]
                        if c and c[0] == "k" and "skuteczn" in s[a1:A]:
                            a0 = a1 = A
                    if key == "mins" and pcg:
                        key = "share"
                    FU = F[key]["u"] if key in F else ""
                    per = re.match(
                        r" (?:na|w|co) (?:mecz\w*|90(?: minut\w*)?|spotkani\w*|kazd\w* mecz\w*)",
                        seg,
                    )
                    sea = re.match(
                        r" (?:co|na|w|przez|w ciagu)(?: (?:kazd\w*|calym|jednym))? (?:sezon\w*|rok\w*)",
                        seg,
                    )
                    now = re.match(
                        r" (?:w |od )?(?:tym|biezac\w*|obecn\w*|poczatku) (?:sezon\w*|rozgryw\w*)",
                        seg,
                    )
                    yr = re.match(
                        r" w (?:ostatnim|ciagu)(?: ostatni\w*)? (?:rok\w*|12 mies\w*)", seg
                    )
                    p90 = bool(per)
                    if key in GOAL:
                        avg = (
                            op == "srednio"
                            or bool(re.search(r"srednio *$", bw))
                            or sea
                            or (last[0] == "avg" and not (per or now or yr))
                        )
                        last[0] = "avg" if avg else last[0]
                        if a < 1.5 and (per or not avg) and not now and not float(a).is_integer():
                            p90 = True
                        key = {
                            "goals": "goals" if p90 else "gs" if now else "sg" if avg else "g12",
                            "a12": "a12" if yr else "as" if now else "sa" if avg else "a12",
                            "ga12": "ga90" if p90 else "ga12",
                        }[key]
                    g = now or sea or per or yr
                    if key in ("fks", "pk", "hg", "outg") and per:
                        pass
                    dv = 100 if F[key]["u"] == "%" and a > 1 else 1
                    r = {z: x / dv for z, x in bounds(a, b).items()}
                    if (
                        F[key]["u"] == "90"
                        and not per
                        and a >= 5
                        and F[key]["g"] in ("Strzelanie",)
                    ):
                        pass
                    add(key, **r)
                    seen.append((A, max(B, a1 if c and c[0] == "f" else B), key, r))
                    if g:
                        e = a1 if c and c[0] == "f" else B
                        s = s[:e] + "\x01" * g.end() + s[e + g.end() :]
                if a1 > a0:
                    qa = re.search(
                        rf"(?:{HI}|{VERY}|srednio|strzela\w*|notuj\w*|zdobywa\w*|liczb\w*|wygran\w*|udan\w*|celn\w*) *$",
                        s[:a0],
                    )
                    x0 = qa.start() if qa and qa.start() >= pv - 1 and c[0] == "k" else a0
                    s = s[:x0] + "\x01" * (a1 - x0) + s[a1:]
                done = True
            elif key == "-":
                done = True
        if done:
            s = s[: A + 1] + "\x01" * max(B - A - 1, 0) + s[B:]
            pos0 = 0 if B <= A + 1 else A + 1
        else:
            pos0 = B if B > pos0 else pos0 + 1
    for x, y in zip(seen, seen[1:]):  # '0,3 xA lub 0,3 xG' = wystarczy jedno
        if x[2] != y[2] and re.fullmatch(r"[ ]*(?:na mecz )?(?:lub|albo)[ ]*", s0[x[1] : y[0] + 1]):
            C[:] = [c for c in C if not (c["f"] in (x[2], y[2]) and c.get("m", "v") == "v")]
            C.append(dict(f="any", of=[dict(f=x[2], **x[3]), dict(f=y[2], **y[3])]))
    # --- statystyki opisane slowami
    pc_ = lambda k, lo: add(k, **({"m": "p"} if k in D.Q else {}), lo=lo)
    q_ = "(?: (?:pod wzgledem|w|na|z|liczb\\w*|jesli chodzi o|ilosc\\w*|gr\\w*|wygrywa\\w*|procent\\w*))*"

    def word(k, lvl_, m):
        lowgood = F[k]["low"]
        if lvl_ == "most":
            if out["sort"] is None:
                out["sort"] = (k, 1 if lowgood else -1)
            else:
                pc_(k, 90)
        elif lvl_ == "low" and k in ("pk", "fkg", "fks", "hg", "outg", "subg", "corner"):
            add(k, hi=0)
        elif lvl_ == "low":
            if lowgood:
                pc_(k, 75)
            else:
                add(k, **({"m": "p"} if k in D.Q else {}), hi=25)
        elif lowgood and k not in ("err", "injm"):
            add(k, **({"m": "p"} if k in D.Q else {}), hi=25)
        elif k == "injm":
            add(k, lo=3)
        elif k in ("pk", "fkg", "hg", "outg", "subg"):
            add(k, lo=1)
        elif k == "fks":
            add(k, lo=3)
        elif k == "corner":
            add(k, lo=1)
        elif k == "over":
            add(k, lo=1)
        elif k in ("ga12", "a12"):
            pc_(k, 90 if lvl_ == "very" else 75)
        elif k in ("lvl",):
            add(k, lo=90 if lvl_ == "very" else 75)
        elif k in ("height", "age", "value", "mins", "startp", "caps", "up", "gap", "q50"):
            return False
        else:
            pc_(k, 90 if lvl_ == "very" else 75)

    take(
        r"(?:nie |bez )(?:lapie |miewa |ma |czest\w* |problemow )*(?:kontuzj\w*|uraz\w*)|zdrow\w*|(?:rzadko|malo) (?:lapie |ma )?(?:kontuzj\w*|kontuzjowan\w*)|odporn\w* na (?:kontuzje|urazy)",
        lambda m: add("injm", hi=2),
    )
    take(r"kontuzjogenn\w*", lambda m: add("injm", lo=8))
    take(
        r"(?:gra(?:l\w*)? |wystepuj\w* |z doswiadczeni\w* |z minutami |doswiadczon\w* )*w (?:europejski\w* )?puchar\w*(?: europejski\w*)?|(?:gra(?:l\w*)? )?w (?:lidze mistrzow|lidze europy|lidze konferencji)|puchar\w* europejski\w*|europejski\w* puchar\w*",
        lambda m: add("cupm", lo=180),
    )
    take(r"(?:nie (?:jest )?|bez )(?:na )?(?:wypozycz\w*)", lambda m: add("loan", no=True))
    take(r"(?:(?:jest |gra |przebywa )?na |do )?wypozycz(?:eni\w*|on\w*)", lambda m: add("loan"))
    take(r"(?:dostepn\w*|gotow\w* do gry)(?: od razu| teraz)?", lambda m: add("now", no=True))
    take(
        r"(?:z )?(?:najwieksz\w* |duz\w* )?(?:potencjal\w*|perspektyw\w*)(?: na (?:wzrost\w*|rozwoj\w*)(?: wartosci| ceny)?)?|(?:ktor\w* )?(?:zyska\w*|zdrozej\w*|podrozej\w*)(?: na wartosci)?",
        lambda m: (add("q50", lo=0.15), out.update(sort=("q50", -1)) if "najwiek" in m[0] else None)
        and None,
    )
    ALLP = re.compile(r"box[ -]?to[ -]?box|od pola karnego do pola karnego|od pola do pola")
    take(ALLP.pattern, lambda m: (add("pos", **{"in": ["SP", "DP"]}), add("b2b", lo=65)) and None)
    for rx, k in RX:
        take(rf"(?:{HI} )?(?:{rx})", lambda m: add("r_" + k, lo=65))
    for k, (a, b, tw) in SK.items():
        rx = f'(?:{a}{"|"+b if b else ""})'
        for nm, qx in (("most", MOST), ("low", LOW), ("very", VERY), ("hi", HI)):
            w = {"hi": "hi", "very": "very", "low": "low", "most": "most"}[nm]
            if take(rf"{qx}{q_} {rx}(?: (?:duzo|czesto|dobrze))?", lambda m: word(k, w, m)):
                break
            if nm in ("hi", "most") and take(
                rf'{rx} (?:{"duzo|czesto|dobrze|sporo|regularnie|wysok"+chr(92)+"w*" if nm=="hi" else MOST})',
                lambda m: word(k, w, m),
            ):
                break
        else:
            if b:
                take(
                    rf"(?:swietnie |dobrze |duzo |czesto )?(?:{b})",
                    lambda m: word(k, "very" if m[0].startswith("swietnie") else "hi", m),
                )
    for k, (a, b, tw) in SK.items():  # sama nazwa statystyki tez jest prosba o mocna strone
        if k not in (
            "height",
            "age",
            "value",
            "mins",
            "startp",
            "caps",
            "up",
            "gap",
            "q50",
            "lvl",
            "err",
            "foul",
            "card",
            "lost",
            "past",
            "injm",
        ):
            take(rf"(?:{a})", lambda m: word(k, "hi", m))
    # --- pozycje
    m = take(
        r"(?:moze|moga|potrafi\w*|umie\w*|zagra\w*)(?: (?:tez|takze|rowniez))?(?: (?:za)?gra\w*)?(?: (?:tez|takze|rowniez))+(?: (?:jako|na|w))? (?P<x>[a-z]+(?: [a-z]+)?)"
    )
    if m:
        for rx, z in PX:
            if re.match(rf"(?:{rx})", m["x"]):
                C.append({"f": "pos", "in": [x for x in z if x[0] != "@"], "min": 0.1, "extra": 1})
                break
    can = re.search(r"(?:moze|moga|potrafi\w*|umie\w*) (?:za)?gra\w*|zarowno|uniwersaln\w*", s)
    ps = []
    m = re.search(
        r" na (?P<a>lew\w*|praw\w*|srodku)(?: stron\w*| obron\w*| skrzydl\w*)? ?(?P<j>i|oraz|lub|albo|jak i)(?: na)? (?P<b>lew\w*|praw\w*|srodku)(?: stron\w*| obron\w*| skrzydl\w*)?(?= |$)",
        s,
    )
    if m:
        df = bool(re.search(r"obron\w*|stoper|wahadl", s))
        sd = lambda w: (
            ("SO" if df else "SP")
            if w[0] == "s"
            else ("LO" if df else "LS") if w[0] == "l" else ("PO" if df else "PS")
        )
        z = [sd(m["a"]), sd(m["b"])]
        s = s[: m.start() + 1] + "\x01" * (m.end() - m.start() - 1) + s[m.end() :]
        C.append({"f": "pos", "in": z, "all": m["j"] in ("i", "oraz", "jak i"), "min": 0.12})
        take(r"obronc\w*|obron\w*|stoper\w*|skrzydl\w*|pomocnik\w*")
        if can:
            take(r"(?:moze|moga|potrafi\w*|umie\w*) (?:za)?gra\w*")
    ofe = re.search(
        r" (?P<k>obronc\w*|stoper\w*|wahadlow\w*) ofensywn\w*| ofensywn\w* (?P<k2>(?:boczn\w* |lew\w* |praw\w* )?(?:obronc|wahadlow)\w*)",
        s,
    )
    side = re.search(r" (?:na |z |po )(?P<s>lew\w*|praw\w*) (?:stron\w*|skrzydl\w*|flan\w*)", s)
    for rx, z in PX:
        while True:
            m = take(rf"(?:(?P<neg>nie|oprocz) )?(?:na )?(?:{rx})")
            if not m:
                break
            neg = {"no": True} if m["neg"] else {}
            add("pos", **{"in": [x for x in z if x[0] != "@"]}, **neg)
            for x in z:
                if x == "@odb":
                    add("r_odb", lo=50)
                elif x == "@lacz" and not re.search(r" (?:lub|albo) ", s):
                    add("r_lacz", lo=60)
    P0 = next((c for c in C if c["f"] == "pos" and not c.get("all") and not c.get("no")), None)
    if side and P0:
        l = side["s"][0] == "l"
        k = {"LS", "LO", "LW"} if l else {"PS", "PO", "PW"}
        z = [x for x in P0["in"] if x in k]
        s = s[: side.start() + 1] + "\x01" * (side.end() - side.start() - 1) + s[side.end() :]
        if z:
            P0["in"] = z
    elif side:
        l = side["s"][0] == "l"
        add("pos", **{"in": ["LO", "LW", "LS"] if l else ["PO", "PW", "PS"]})
        s = s[: side.start() + 1] + "\x01" * (side.end() - side.start() - 1) + s[side.end() :]
    take(r"odwrocon\w*", lambda m: add("inv"))
    if ofe or (P0 and set(P0["in"]) <= {"LO", "LW", "PO", "PW"} and re.search(r" ofensywn\w*", s)):
        take(r"ofensywn\w*", lambda m: add("r_bofen", lo=65))
    elif P0 and set(P0["in"]) <= {"LO", "LW", "PO", "PW"} and re.search(r" defensywn\w*", s):
        take(r"defensywn\w*", lambda m: add("r_bdef", lo=65))
    take(
        r"defensywn\w*|dobr\w* w (?:obronie|defensywie)|mocn\w* w (?:obronie|defensywie)",
        lambda m: add("ar_obr", lo=65),
    )
    take(
        r"ofensywn\w*|(?:dobr\w* |mocn\w* )?w (?:ofensywie|ataku)|ofensyw\w*",
        lambda m: (
            add("r_bofen", lo=65)
            if P0 and set(P0["in"]) <= {"LO", "LW", "PO", "PW"}
            else add("ar_kre", lo=60)
        ),
    )
    # --- cechy i stan
    take(r"lewonoz\w*|lew\w* nog\w*", lambda m: add("foot", **{"in": ["left"]}))
    take(r"prawonoz\w*|praw\w* nog\w*", lambda m: add("foot", **{"in": ["right"]}))
    take(r"obunoz\w*|dwunoz\w*|ob(?:u|ie|iema) nog\w*", lambda m: add("foot", **{"in": ["both"]}))
    take(
        r"(?:(?P<n>bez|spadek|slab\w*|poza) )?(?:w |z )?(?:dobr\w* |wysok\w* |swietn\w* |zyciow\w* |top )?(?:form\w*)|w gazie|trenduj\w*|na fali|rozpedzon\w*",
        lambda m: add("form", **({"hi": -1.28} if m["n"] else {"lo": 1.28})),
    )
    take(
        r"(?:regularnie|zawsze|stale) gra\w*|gra\w* regularnie|podstawow\w*(?: gracz\w*| zawodnik\w*)?|w podstawowym skladzie|pewn\w* miejsc\w*",
        lambda m: add("share", lo=0.6),
    )
    take(r"rezerwow\w*|z lawki|malo gra\w*|gra\w* malo", lambda m: add("startp", hi=0.4))
    take(
        r"(?:z )?reprezenta\w*(?: kraju| polski)?|kadrowicz\w*|gra\w* w (?:reprezentacji|kadrze)",
        lambda m: add("caps", lo=1),
    )
    take(
        r"wszechstronn\w*|uniwersaln\w*|(?:na )?(?:kilku|wielu|roznych) pozycjach",
        lambda m: add("multi", lo=2),
    )
    take(
        r"niedoszacowan\w*|niedowartosciowan\w*|niedoceni\w*|okazj\w*(?: cenow\w*)?|okazyjn\w*|tansz\w* niz (?:wynika|powinien)\w*(?: z gry)?",
        lambda m: add("gap", lo=0.13),
    )
    take(
        r"rowny|rowna|rowne|rown\w* form\w*|stabiln\w*|powtarzaln\w*", lambda m: add("cons", lo=70)
    )
    take(
        r"rozwija\w*(?: sie)?|robi\w* postep\w*|postep\w*|rozwojow\w*", lambda m: add("prog", lo=70)
    )
    take(
        r"(?:gotow\w* na |do |na )?(?:wyzsz\w*|silniejsz\w*) (?:lig\w*|poziom\w*)",
        lambda m: add("up", lo=0.25),
    )
    hasage = any(c["f"] == "age" for c in C)
    take(r"najmlodsz\w*|najmlodsi", lambda m: out.update(sort=("age", 1)))
    take(
        r"mlod\w*|mlodziez\w*|nastolat\w*|talent\w*|utalentowan\w*",
        lambda m: None if hasage else add("age", hi=19 if m[0].startswith("nastol") else 21),
    )
    take(r"doswiadcz\w*|ogran\w*|weteran\w*", lambda m: None if hasage else add("age", lo=28))
    take(r"najtansz\w*|najtansi", lambda m: out.update(sort=("value", 1)))
    take(r"najdrozsz\w*|najdrozsi|najcenniejsz\w*", lambda m: out.update(sort=("value", -1)))
    take(
        r"najlepsz\w*|najlepsi|najlepiej(?= *$)|top",
        lambda m: out.update(sort=out["sort"] or ("lvl", -1)),
    )
    if any(c["f"] == "value" for c in C):
        take(r"tani\w*|niedrog\w*")
    else:
        take(
            r"tani\w*|niedrog\w*|budzetow\w*",
            lambda m: add("value", hi=1e6) or notes.append("„tani” przyjęto jako do 1 mln €"),
        )
    take(
        r"wysok\w*|rosl\w*|wyrosnie\w*",
        lambda m: add("height", lo=188) or notes.append("„wysoki” przyjęto jako od 188 cm"),
    )
    take(
        r"nisk\w*|drobn\w*",
        lambda m: add("height", hi=175) or notes.append("„niski” przyjęto jako do 175 cm"),
    )
    # --- kluby Ekstraklasy, potem reszta slow: nazwiska, kluby, literowki
    for rx, n in CLUBX.items():
        i = next((k for k, v in D.clubs.items() if v == n), None)
        if i:
            take(
                rf"(?:(?P<neg>nie|oprocz|poza)(?: z| ze| w)? )?(?:(?:z|ze|w|we) )?(?:{rx})",
                lambda m: add("club", **{"in": [i]}, **({"no": True} if m["neg"] else {})),
            )
    left = [
        w
        for w in re.sub(r"[\x01,]+", " ", s).split()
        if not re.fullmatch(STOP, w) and len(w) > 1 and not re.fullmatch(r"[-–/+.\d%€]+", w)
    ]
    unk = []
    name = []
    if left:
        for w in left:
            (name if len(w) > 2 and any(" " + w in " " + t for t in D.txt) else unk).append(w)
        if name:
            z = [t for t in D.txt if all(x in t for x in name)]
            if z:
                C.append(dict(f="txt", q=" ".join(name)))
            else:
                unk += name
    if unk and fix:
        r = nz(q)
        fx = []
        for w in unk:
            c = difflib.get_close_matches(w, VOC, 1, 0.8) if len(w) >= 5 else []
            if c:
                r = re.sub(rf"\b{re.escape(w)}\b", c[0], r)
                fx.append((w, c[0]))
        if fx:
            o = parse(r, D, False)
            o["fixed"] = fx
            return o
    out.update(conds=[{**c, "label": label(c, D)} for c in C], words=unk, nope=nope, notes=notes)
    return out


# ---- wynik ----
VEC = [
    "xg_non_penalty",
    "xa",
    "total_shots",
    "touches_in_opposition_box",
    "chances_created",
    "dribbles_succeeded",
    "passes_into_final_third",
    "passes_completed",
    "crosses_completed",
    "tackles",
    "interceptions",
    "recoveries",
    "aerial_duels_won",
    "duel",
    "pass_acc",
]


def dist(a, b):
    k = [x for x in VEC if a["st"] and b["st"] and x in a["st"] and x in b["st"]]
    return (
        999
        if len(k) < 9 or a["g"] != b["g"]
        else math.sqrt(sum((a["st"][x][1] - b["st"][x][1]) ** 2 for x in k) / len(k))
    )


def score(D, C):
    """dopasowanie 0-100: jak mocny jest w tym, o co pytano (60%), ogolny poziom (30%), regularnosc gry (10%)"""
    n = len(D.P)
    z = []
    g = ref(C)
    for c in C:
        k = c["f"]
        if k == "zas":
            continue  # to warunek dostepnosci, a nie jakosci: latwiejszy do sciagniecia nie znaczy lepszy
        if (
            k in F
            and (k in D.Q or F[k]["u"] == "pct")
            and not (c.get("hi") is not None and c.get("lo") is None and not c.get("nice"))
        ):
            v = D.pct(k, g) if k in D.Q else D.V[k]
            z.append(np.where(np.isnan(v), 20, v))
        elif c.get("nice"):
            z.append(np.where(D.mask(c), 100, np.maximum(0, 60 - 60 * np.minimum(D.miss(c), 1))))
    lv = np.where(np.isnan(D.mkt), 25, D.mkt)
    sh = np.nan_to_num(D.V["share"]) * 100
    return (0.6 * np.mean(z, axis=0) + 0.3 * lv + 0.1 * sh) if z else (0.98 * lv + 0.02 * sh)


def find(D, conds, similar=None, scope="all", base=None):
    g = ref(conds)
    conds = [{**c, "g": g} for c in conds]
    must = [c for c in conds if not c.get("nice")]
    n = len(D.P)
    b = np.ones(n, bool) if scope == "all" else D.ek.copy()
    if base is not None:
        b &= base
    ds = None
    if similar in D.ix:
        r = D.P[D.ix[similar]]
        ds = np.array([dist(r, p) if p["id"] != similar else 999 for p in D.P])
        b &= ds < 36
    M = [D.mask(c) for c in must]
    bad = np.sum([~m for m in M], axis=0) if M else np.zeros(n, int)
    ok = b & (bad == 0)
    info = []
    for c, m in zip(must, M):
        info.append(
            dict(
                bez=int((b & (bad - (~m) == 0)).sum()),
                nie_wiem=int((b & (bad - (~m) == 0) & D.unknown(c)).sum()),
            )
        )
    near = []
    if len(M) > 1:
        for c, m in zip(must, M):
            i = np.where(b & (bad == 1) & ~m)[0]
            if len(i):
                d = D.miss(c)[i]
                for a, x in zip(i, d):
                    if x <= 1.2:
                        near.append((float(x), int(a), c))
        near.sort(key=lambda t: t[0])
    return dict(ok=ok, info=info, near=near[:12], dist=ds, score=score(D, conds))
