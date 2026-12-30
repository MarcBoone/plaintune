# Plaintune

macOS-muziekspeler voor een lokale bibliotheek. Heette tot en met versie 2.2 Mijn Muziek. De app is tweetalig (Nederlands en Engels); commentaar en commits zijn Nederlands. Licentie: GPL-3.0-or-later, vanwege `vendor/mutagen`.

## Opbouw

- `mac/main.m`: Mac-venster (AppKit + WKWebView), menubalk en Dock. Start `server-start` en laadt `http://127.0.0.1:47816/`. Declareert zelf de gebruikte AppKit-klassen, zodat bouwen zonder SDK kan. Importeer dus geen Apple-headers; voeg een ontbrekende methode toe aan de `@interface` bovenin. Handmatig geheugenbeheer (geen ARC).
- `mac/server-start`: neemt eenmalig de gegevens van Mijn Muziek over, zoekt Python (eerst de meegeleverde) en start `server.py` op de achtergrond.
- `speler/server.py`: lokale webserver, alleen standaardbibliotheek plus `vendor/mutagen`. Scant mappen, leest tags, levert audio (met Range), zet formaten om en zoekt hoezen.
- `speler/index.html`: de hele bediening in één bestand, zonder bouwstap of afhankelijkheden.
- `tools/macos-stubs`: linkstubs om met zig te bouwen als er geen Xcode-hulpmiddelen zijn. Gebruikt `main.m` een nieuwe klasse, voeg die dan toe aan de `.tbd` van het juiste framework.

## Opdrachten

- Bouwen: `./bouw.sh`; bouwen, installeren en openen: `./bouw.sh --installeer`; installer met Python erin: `./bouw.sh --dmg`
- Tests: `python3 -m unittest discover -s tests` en `node --test tests/*.test.mjs`
- Zonder venster ontwikkelen: `MM_NOOPEN=1 MM_DATA=/tmp/mm MM_PORT=47817 python3 speler/server.py` (vereist `PYTHONPATH=vendor`), open daarna `http://127.0.0.1:47817/`. De server stopt 2 minuten na de start als er geen venster opent, en anders 15 seconden nadat het venster sluit.

## Afspraken

- Elke zichtbare tekst heeft twee talen: `tx("nl","en")` in `index.html` (vaste HTML via de tabel `EN`), `T(@"nl", @"en")` in `main.m`. De server stuurt foutcodes; `ERR` in `index.html` maakt er tekst van. Werk `README.md` en `README.nl.md` samen bij.
- Muziekbestanden zijn alleen-lezen. Nooit wijzigen, hernoemen of verwijderen.
- De server luistert alleen op 127.0.0.1, controleert de `Host`-header en eist `X-Plaintune: 1` bij POST. Houd dat zo.
- Zet tekst uit tags altijd door `esc()` voordat die in HTML komt.
- `server.py` moet op Python 3.8 draaien. Netwerkverkeer gaat via `/usr/bin/curl`, omdat Python op macOS soms geen certificaten heeft.
- Verhoog `VERSION` in `server.py` bij elke wijziging aan de server: een nieuwe versie vervangt daarmee een server die nog draait. Verhoog bij een uitgave ook de versies in `mac/Info.plist`.
- Een ander icoon krijgt een nieuwe bestandsnaam (ook in `Info.plist` en `bouw.sh`), anders toont macOS het oude uit de cache.

## Albumindeling (`organize()` in `index.html`)

Afgestemd op een echte bibliotheek met ontbrekende albumartiesten, een map per artiest voor verzamelalbums, dubbele kopieën in verschillende formaten en wisselende schrijfwijzen.

- `akey()` voegt schrijfwijzen samen (Bløf/blof, AC/DC/ACDC, "en"/"&").
- "CD 2" achter de albumnaam wordt een schijfnummer.
- Een album met veel verschillende artiesten wordt een verzamelalbum; gelijknamige albums (Greatest Hits) blijven per artiest gescheiden.
- Bij dubbele nummers binnen een album blijft de beste kwaliteit over. De rest is alleen verborgen.
- Albumsleutels worden ook gebruikt in `hoezen.json`. Verander de sleutelopbouw niet zonder die gegevens mee te nemen.

## Nog open

- Alleen gebouwd voor Apple-chips.
- Afspeellijsten en favorieten verwijzen naar een hash van het bestandspad. Verplaatste bestanden verdwijnen daardoor uit de lijsten.
