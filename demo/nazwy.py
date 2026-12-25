"""Wymyslone nazwiska, miasta i kluby. Nazwiska skladamy z sylab, zeby nie wskazywaly prawdziwych pilkarzy."""

IM = {
    "POL": "Adam Antoni Bartosz Cezary Damian Dawid Filip Gustaw Hubert Igor Jan Jakub Kacper Kamil Karol Leon Maciej Marcel Mateusz Michał Nikodem Olaf Oskar Patryk Paweł Piotr Szymon Tomasz Wiktor Wojciech".split(),
    "CZ": "Adam Daniel David Dominik Filip Jakub Jan Jiří Lukáš Marek Martin Matěj Michal Ondřej Pavel Petr Roman Šimon Tomáš Vojtěch".split(),
    "SK": "Anders Emil Erik Gustav Henrik Isak Jens Jonas Kasper Lars Magnus Mikkel Nils Oskar Rasmus Simon Sven Tobias Viktor William".split(),
    "DE": "Anton Benedikt Clemens Fabian Felix Finn Florian Jannik Jonas Julian Konrad Leon Lukas Marius Moritz Niklas Paul Philipp Simon Timo".split(),
    "RO": "Adrián Álvaro André Bruno Carlos Diego Fábio Gonzalo Hugo Iván Joel Jorge Luca Manuel Marco Mateo Pablo Rafael Rui Sergio Tiago".split(),
    "BA": "Aleksandar Andrej Bojan Boris Dario Darko Filip Goran Igor Ivan Luka Marko Matej Milan Miloš Nemanja Nikola Petar Stefan Vuk".split(),
    "EN": "Alfie Archie Ben Callum Charlie Connor Dan Elliot Finley George Harry Jack Jamie Joe Lewis Oliver Reece Ryan Sam Toby".split(),
    "AF": "Abdou Amadou Bakary Boubacar Cheikh Ibrahim Issa Kwame Lamine Mamadou Moussa Ousmane Samuel Seydou Yaw".split(),
}
NA = {
    "POL": (
        "Borz Chlew Dręb Gąsz Jarzy Klusz Krzem Łopusz Mrzyg Osmal Pruch Rząd Skórz Szczep Świdr Trzmiel Wierzb Wróż Zdań Żelaz".split(),
        "owiak ewski iński icki anek ocha ul cki ecki yk".split(),
    ),
    "CZ": (
        "Bře Dvoř Hlav Jež Kov Křiv Mlýn Nov Par Skal Smrž Stráž Vrb Zem".split(),
        "ánek ouš íček ota enec ulík ač inský".split(),
    ),
    "SK": (
        "Berg Dal Fjeld Gran Holm Kvist Lind Nord Sten Strand Sund Vest".split(),
        "agård elius ersøy evik mark oft qvist rud".split(),
    ),
    "DE": (
        "Alt Brunn Ecker Falken Grün Hagen Kessel Linden Ried Stein Wald Zeil".split(),
        "bichler gruber hausner inger mayrhof reiter wein acker".split(),
    ),
    "RO": (
        "Al Bar Cal Fer Gal Mar Mon Pal Quin Ser Tor Val Vil".split(),
        "arenas edeira ibarro ocha oredo tejo undez urrea".split(),
    ),
    "BA": (
        "Brask Dobv Grav Jovr Knesk Mivk Obrav Radv Stovk Vidr Zlatk".split(),
        "arević enko ičević ojčić olović unac ušić".split(),
    ),
    "EN": (
        "Ash Black Bram Cold Crow Dun Fair Hawk Marsh Old Thorn Whit".split(),
        "bridge combe ford ham hurst ley stead worth".split(),
    ),
    "AF": (
        "Ab Bam Dia Fof Kam Kon San Sek Tou Yan".split(),
        "adou anté bara emba ikou ondo ouma ussé".split(),
    ),
}
# kraj: (kod, grupa nazwisk)
KRAJ = {
    "Poland": ("POL", "POL"),
    "Czech Republic": ("CZE", "CZ"),
    "Slovakia": ("SVK", "CZ"),
    "Sweden": ("SWE", "SK"),
    "Denmark": ("DEN", "SK"),
    "Norway": ("NOR", "SK"),
    "Germany": ("GER", "DE"),
    "Austria": ("AUT", "DE"),
    "Switzerland": ("SUI", "DE"),
    "Spain": ("ESP", "RO"),
    "Portugal": ("POR", "RO"),
    "Brazil": ("BRA", "RO"),
    "Italy": ("ITA", "RO"),
    "Romania": ("ROU", "RO"),
    "Serbia": ("SRB", "BA"),
    "Croatia": ("CRO", "BA"),
    "Slovenia": ("SVN", "BA"),
    "England": ("ENG", "EN"),
    "Scotland": ("SCO", "EN"),
    "Netherlands": ("NED", "DE"),
    "Senegal": ("SEN", "AF"),
    "Ghana": ("GHA", "AF"),
    "Mali": ("MLI", "AF"),
}
KLUBY_PL = [
    "Orkan Modrzyca",
    "Grom Starogaj",
    "Wicher Wrzosów",
    "Iskra Bursztynów",
    "Kometa Karpiny",
    "Żubr Zalesin",
    "Burza Mglica",
    "Meteor Jaskrów",
    "Gryf Portowiec",
    "Płomień Hutnica",
    "Latarnik Falogród",
    "Czapla Jeziorzec",
    "Ryś Borowica",
    "Bóbr Trzcianów",
    "Tur Dąbrzyca",
    "Kruk Wieżyca",
    "Strumień Młynów",
    "Halny Podszczyt",
]
MIASTA = [k.split(" ", 1)[1] for k in KLUBY_PL] + [
    "Szuwarów",
    "Lipogród",
    "Kamienicz",
    "Złotopole",
    "Rosówka",
    "Mroźna",
    "Wierzbnica",
    "Polanów Dolny",
]
OBCE = (
    "Al Bra Cor Del Er Fal Gor Hol Il Jas Kel Lor Mar Nor Or Pel Rav Sol Tar Ul Ver Wal Zel".split(),
    "berg dova elia ento grad holt ica mark mere nitz ora sund ton una vik".split(),
    ["FC {}", "{} United", "Sporting {}", "{} 04", "Athletic {}", "{} City", "Racing {}", "SK {}"],
)
AGENCJE = [
    "Boczna Linia",
    "Agencja Dziesiątka",
    "Trzeci Słupek",
    "Wolny Agent i Wspólnicy",
    "Drugi Gwizdek",
]
