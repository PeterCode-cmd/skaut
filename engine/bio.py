"""Krok 8d: karta zawodnika: flaga, miejsce urodzenia, kariera klub po klubie, reprezentacja, trofea, agencja.
Zrodla: profil FotMob (kariera, reprezentacja, trofea) i otwarty zbior Transfermarkt (miejsce urodzenia, drugi paszport, agencja). Wynik: data/engine/app/bio.json
"""

import gzip, os, re
from .base import *
from .m_fee import tm_ids
from scout.fields import NATPL
from scout.common import norm

RAW = D / "raw_scrape/fotmob/players"
ISO = dict(
    l.split(":")
    for l in "ESP:ES FRA:FR ITA:IT GER:DE SRB:RS NED:NL NOR:NO DEN:DK POL:PL SWE:SE BRA:BR USA:US POR:PT CZE:CZ CRO:HR ROU:RO BEL:BE HUN:HU AUT:AT SUI:CH TUR:TR GRE:GR ARG:AR NGA:NG SEN:SN GHA:GH MAR:MA BIH:BA JPN:JP CIV:CI SVK:SK CMR:CM MLI:ML URU:UY COL:CO SVN:SI CAN:CA AUS:AU FIN:FI ALG:DZ KVX:XK ISL:IS UKR:UA IRL:IE GUI:GN MNE:ME ALB:AL ISR:IL COD:CD MKD:MK TUN:TN GEO:GE ANG:AO BFA:BF ECU:EC SUR:SR JAM:JM GAM:GM CHI:CL VEN:VE BUL:BG MEX:MX CPV:CV GNB:GW RUS:RU KOR:KR CYP:CY TOG:TG NZL:NZ CGO:CG RSA:ZA HAI:HT MTQ:MQ PAR:PY GLP:GP EST:EE CRC:CR MDA:MD MTN:MR CUW:CW PER:PE IDN:ID ARM:AM GAB:GA BEN:BJ COM:KM KEN:KE IRQ:IQ UGA:UG PAN:PA MAD:MG ZIM:ZW EQG:GQ EGY:EG HON:HN LUX:LU LTU:LT ZAM:ZM BLR:BY LVA:LV TRI:TT IRN:IR SLE:SL CTA:CF FRO:FO AZE:AZ MOZ:MZ UZB:UZ PHI:PH LBR:LR SYR:SY BDI:BI DOM:DO TAN:TZ ERI:ER LBY:LY MLT:MT JOR:JO PLE:PS CHA:TD NIG:NE FGU:GF GUA:GT STL:LC SOM:SO SLV:SV PUR:PR KSA:SA KAZ:KZ MRI:MU LIE:LI BHR:BH NAM:NA THA:TH GRN:GD BAN:BD DMA:DM GIB:GI SKN:KN BRB:BB QAT:QA MWI:MW AND:AD GUY:GY BOL:BO CUB:CU STP:ST PAK:PK KGZ:KG UAE:AE RWA:RW LIB:LB AFG:AF LCA:LC BOT:BW".split()
)
UK = {"ENG": "gbeng", "SCO": "gbsct", "WAL": "gbwls"}


def flag(c):
    if c in UK:
        return "\U0001f3f4" + "".join(chr(0xE0000 + ord(k)) for k in UK[c]) + chr(0xE007F)
    return "".join(chr(0x1F1E6 + ord(k) - 65) for k in ISO[c]) if c in ISO else None


# nazwy, ktorych nie ma w slowniku wyszukiwarki
PLX = {
    "Côte d'Ivoire": "Wybrzeże Kości Słoniowej",
    "Cote d'Ivoire": "Wybrzeże Kości Słoniowej",
    "Republic of Ireland": "Irlandia",
    "Cape Verde": "Wyspy Zielonego Przylądka",
    "Korea Republic": "Korea Południowa",
    "South Korea": "Korea Południowa",
    "Korea, South": "Korea Południowa",
    "The Gambia": "Gambia",
    "Gambia": "Gambia",
    "Curacao": "Curaçao",
    "Curaçao": "Curaçao",
    "Turkiye": "Turcja",
    "Turkey": "Turcja",
    "Central African Rep.": "Republika Środkowoafrykańska",
    "Central African Republic": "Republika Środkowoafrykańska",
    "United States": "USA",
    "Czech Republic": "Czechy",
    "Bosnia-Herzegovina": "Bośnia i Hercegowina",
    "Macedonia": "Macedonia Północna",
    "Russia": "Rosja",
    "Chile": "Chile",
    "Mexico": "Meksyk",
    "Paraguay": "Paragwaj",
    "Peru": "Peru",
    "Togo": "Togo",
    "Angola": "Angola",
    "Burkina Faso": "Burkina Faso",
    "Suriname": "Surinam",
    "Congo": "Kongo",
    "Haiti": "Haiti",
    "Martinique": "Martynika",
    "Guadeloupe": "Gwadelupa",
    "Estonia": "Estonia",
    "Costa Rica": "Kostaryka",
    "Moldova": "Mołdawia",
    "Mauritania": "Mauretania",
    "Indonesia": "Indonezja",
    "Armenia": "Armenia",
    "Gabon": "Gabon",
    "Benin": "Benin",
    "Comoros": "Komory",
    "Kenya": "Kenia",
    "Iraq": "Irak",
    "Uganda": "Uganda",
    "Panama": "Panama",
    "Madagascar": "Madagaskar",
    "Zimbabwe": "Zimbabwe",
    "Equatorial Guinea": "Gwinea Równikowa",
    "Egypt": "Egipt",
    "Honduras": "Honduras",
    "Luxembourg": "Luksemburg",
    "Lithuania": "Litwa",
    "Zambia": "Zambia",
    "Belarus": "Białoruś",
    "Latvia": "Łotwa",
    "Trinidad and Tobago": "Trynidad i Tobago",
    "Iran": "Iran",
    "Sierra Leone": "Sierra Leone",
    "Faroe Islands": "Wyspy Owcze",
    "Azerbaijan": "Azerbejdżan",
    "Mozambique": "Mozambik",
    "Uzbekistan": "Uzbekistan",
    "Philippines": "Filipiny",
    "Liberia": "Liberia",
    "Syria": "Syria",
    "Burundi": "Burundi",
    "Dominican Republic": "Dominikana",
    "Tanzania": "Tanzania",
    "Eritrea": "Erytrea",
    "Libya": "Libia",
    "Malta": "Malta",
    "Jordan": "Jordania",
    "Palestine": "Palestyna",
    "Chad": "Czad",
    "Niger": "Niger",
    "French Guiana": "Gujana Francuska",
    "Guatemala": "Gwatemala",
    "St. Lucia": "Saint Lucia",
    "Saint Lucia": "Saint Lucia",
    "Somalia": "Somalia",
    "El Salvador": "Salwador",
    "Puerto Rico": "Portoryko",
    "Saudi Arabia": "Arabia Saudyjska",
    "Kazakhstan": "Kazachstan",
    "Mauritius": "Mauritius",
    "Liechtenstein": "Liechtenstein",
    "Bahrain": "Bahrajn",
    "Namibia": "Namibia",
    "Thailand": "Tajlandia",
    "Grenada": "Grenada",
    "Bangladesh": "Bangladesz",
    "Dominica": "Dominika",
    "Gibraltar": "Gibraltar",
    "St. Kitts and Nevis": "Saint Kitts i Nevis",
    "Barbados": "Barbados",
    "Qatar": "Katar",
    "Malawi": "Malawi",
    "Andorra": "Andora",
    "Guyana": "Gujana",
    "Bolivia": "Boliwia",
    "Cuba": "Kuba",
    "São Tomé e Príncipe": "Wyspy Świętego Tomasza i Książęca",
    "Pakistan": "Pakistan",
    "Kyrgyz Republic": "Kirgistan",
    "United Arab Emirates": "Zjednoczone Emiraty Arabskie",
    "Rwanda": "Rwanda",
    "Lebanon": "Liban",
    "Afghanistan": "Afganistan",
    "Botswana": "Botswana",
    "Réunion": "Reunion",
    "Mayotte": "Majotta",
    "Singapore": "Singapur",
    "Isle of Man": "Wyspa Man",
    "Sint Maarten": "Sint Maarten",
    "Bermuda": "Bermudy",
    "Yugoslavia (Republic)": "dawna Jugosławia",
    "Jugoslawien (SFR)": "dawna Jugosławia",
    "Serbia and Montenegro": "dawna Serbia i Czarnogóra",
    "CSSR": "dawna Czechosłowacja",
    "UdSSR": "dawny ZSRR",
    "Zaire": "DR Konga",
}
pl = lambda n: None if not isinstance(n, str) else PLX.get(n) or NATPL.get(n) or n
TRO = {
    "Super Cup": "Superpuchar",
    "Cup": "Puchar kraju",
    "Champions League": "Liga Mistrzów",
    "Europa League": "Liga Europy",
    "Conference League": "Liga Konferencji",
    "UEFA Super Cup": "Superpuchar Europy",
    "FIFA Club World Cup": "Klubowe mistrzostwa świata",
    "World Cup": "Mistrzostwa świata",
    "EURO": "Mistrzostwa Europy",
    "EURO U21": "Mistrzostwa Europy U21",
    "EURO U19": "Mistrzostwa Europy U19",
    "EURO U17": "Mistrzostwa Europy U17",
    "UEFA Nations League": "Liga Narodów",
}


def NUM(v):
    w = re.search(r"\d+", str(v)) if v is not None else None
    return int(w[0]) if w else None  # FotMob dopisuje gwiazdke przy niepelnych danych


def YM(v):
    """rok i miesiac; zrodlo podaje raz tekst, raz liczbe milisekund"""
    if not v:
        return None
    return (
        str(pd.Timestamp(v, unit="ms" if abs(v) > 1e11 else "s"))[:7]
        if isinstance(v, (int, float))
        else str(v)[:7]
    )


def career(c):
    """kluby od najnowszego; powroty z wypozyczenia bez meczu pomijamy, kolejne wpisy tego samego klubu laczymy"""
    o = []
    i = NUM
    for e in c:
        a, g = i(e.get("appearances")), i(e.get("goals"))
        tt = (e.get("transferType") or {}).get("localizationKey", "")
        if "back_from_loan" in tt and not a and not e.get("active"):
            continue
        r = [
            e["team"],
            e.get("teamId"),
            YM(e.get("startDate")),
            YM(e.get("endDate")),
            a,
            g,
            "loan" in tt and "back" not in tt,
        ]
        if o and o[-1][0] == r[0] and not (o[-1][6] != r[6]):
            q = o[-1]
            q[2] = min(q[2], r[2]) if r[2] and q[2] else q[2] or r[2]
            q[4] = (q[4] or 0) + (a or 0) if q[4] is not None or a is not None else None
            q[5] = (q[5] or 0) + (g or 0) if q[5] is not None or g is not None else None
        else:
            o.append(r)
    return o


def main():
    P_ = json.load(open(E / "app/players.json"))
    t = pd.read_csv(
        D / "raw/players.csv.gz",
        usecols=[
            "player_id",
            "country_of_birth",
            "city_of_birth",
            "country_of_citizenship",
            "agent_name",
            "date_of_birth",
        ],
    ).set_index("player_id")
    m = tm_ids().set_index("player_id").tm_id.to_dict()
    s = lambda v: (
        re.sub(r"\s+", " ", v.replace("\xa0", " ")).strip()
        if isinstance(v, str) and v.strip()
        else None
    )
    CODE = {}
    O = {}
    born = pd.read_parquet(E / "born.parquet").born
    nof = set()
    J = {}
    for p in P_:
        f = RAW / f"{p['id']}.json.gz"
        if f.is_file():
            d = json.load(gzip.open(f))
            J[p["id"]] = d = (d.get("pageProps") or d).get("data") or d
            for x in d.get("playerInformation") or []:
                if x.get("countryCode"):
                    CODE.setdefault(x["value"]["fallback"], x["countryCode"])
    CODE.update(
        {
            "United States": "USA",
            "Czech Republic": "CZE",
            "Bosnia-Herzegovina": "BIH",
            "Korea, South": "KOR",
            "Turkey": "TUR",
            "Macedonia": "MKD",
            "Cote d'Ivoire": "CIV",
            "Zaire": "COD",
        }
    )
    for p in P_:
        d = J.get(p["id"]) or {}
        o = {}
        c = next((x for x in d.get("playerInformation") or [] if x.get("countryCode")), None)
        n = c["value"]["fallback"] if c else p["nat"]
        cd = c["countryCode"] if c else CODE.get(n)
        o["kraj"] = pl(n)
        o["fl"] = flag(cd) if cd else None
        if n and not o["fl"]:
            nof.add((n, cd))
        b = ((d.get("birthDate") or {}).get("utcTime") or "")[:10]
        o["ur"] = b if "1975" < b < "2013" else None
        r = t.loc[m[p["id"]]] if m.get(p["id"]) in t.index else None
        if r is not None and (
            not o["ur"] or str(r.date_of_birth)[:10] == o["ur"]
        ):  # inna data urodzenia = zle dopasowanie, wtedy nic nie bierzemy
            o["miasto"] = s(r.city_of_birth)
            q = s(r.country_of_birth)
            z = s(r.country_of_citizenship)
            o["agent"] = s(r.agent_name)
            if q and pl(q) != o["kraj"]:
                o["kraj_ur"] = pl(q)
                o["fl_ur"] = flag(CODE[q]) if q in CODE else None
            if z and pl(z) != o["kraj"]:
                o["kraj2"] = pl(z)
                o["fl2"] = flag(CODE[z]) if z in CODE else None
        k = (d.get("careerHistory") or {}).get("careerItems") or {}
        g = lambda key: [e for e in ((k.get(key) or {}).get("teamEntries") or [])]
        o["kar"] = career(g("senior"))
        a = next((e for e in g("senior") if e.get("active")), None)
        o["od"] = YM(a.get("startDate")) if a and a.get("teamId") == p["team"] else None
        nt = lambda key: [
            [pl(e["team"]), NUM(e.get("appearances")) or 0, NUM(e.get("goals")) or 0]
            for e in g(key)
            if (NUM(e.get("appearances")) or 0) > 0
        ]
        o["kadra"] = nt("national team")
        o["mlodz"] = sorted(
            nt("national team youth"), key=lambda e: -int((re.search(r"U(\d+)", e[0]) or [0, 0])[1])
        )
        o["mlodz"] = [
            [("U" + w[1]) if (w := re.search(r"U(\d+)", e[0])) else e[0], e[1], e[2]]
            for e in o["mlodz"]
        ]
        o["tro"] = sorted(
            [
                [
                    TRO.get(x["leagueName"], x["leagueName"]),
                    (
                        pl({v: k_ for k_, v in CODE.items()}.get(w.get("ccode")))
                        if w.get("ccode") and w["ccode"] != "INT"
                        else None
                    ),
                    w["teamName"],
                    sorted(x["seasonsWon"]),
                ]
                for w in ((d.get("trophies") or {}).get("playerTrophies") or [])
                for x in w["tournaments"]
                if x["seasonsWon"]
            ],
            key=lambda e: e[3][-1],
            reverse=True,
        )
        O[p["id"]] = {a_: b_ for a_, b_ in o.items() if b_ not in (None, [], "")}
    json.dump(O, open(E / "app/bio.json", "w"), ensure_ascii=False, separators=(",", ":"))
    n = len(O)
    print(
        {
            k: round(sum(k in v for v in O.values()) / n, 2)
            for k in (
                "fl",
                "kraj",
                "ur",
                "miasto",
                "kraj_ur",
                "kraj2",
                "agent",
                "kar",
                "od",
                "kadra",
                "mlodz",
                "tro",
            )
        },
        "bez flagi",
        nof,
        "EK",
        {
            k: round(np.mean([k in O[p["id"]] for p in P_ if p["ek"]]), 2)
            for k in ("fl", "ur", "miasto", "agent", "kar", "od", "kadra")
        },
        os.path.getsize(E / "app/bio.json") // 1024,
        "KB",
    )
    en = [v["kraj"] for v in O.values() if v.get("kraj")]
    print(sorted(set(en)))


if __name__ == "__main__":
    main()
