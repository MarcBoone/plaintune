# Plaintune

[English](README.md)

Een muziekspeler voor macOS die je eigen muziekbestanden afspeelt. Zonder reclame, zonder account en zonder abonnement.

- Speelt mp3, flac, m4a/aac, ALAC, wav, aiff, ogg en opus. Andere soorten (wma, ape, wv, dsf) worden omgezet met ffmpeg, als dat is geïnstalleerd.
- Bladeren op album, artiest en nummer, met zoeken, afspeellijsten, favorieten en een wachtrij.
- Deelt een rommelige bibliotheek slim in: verzamelalbums blijven heel, schrijfwijzen van artiesten worden samengevoegd en dubbele nummers verborgen. Je muziekbestanden worden nooit gewijzigd.
- Zoekt ontbrekende albumhoezen op via iTunes en Deezer. Daarbij worden alleen de namen van artiest en album verstuurd; dit is uit te zetten.
- In het Nederlands en Engels; de app volgt de taal van je Mac.

## Installeren

Nodig: een Mac met Apple-chip (M1 of nieuwer) en macOS 12 of nieuwer.

1. Download de `.dmg` van de [releasepagina](https://github.com/MarcBoone/plaintune/releases), open hem en sleep Plaintune naar Apps.
2. Open Plaintune. macOS houdt de app de eerste keer tegen, omdat Apple hem niet heeft gecontroleerd (daarvoor is een betaald ontwikkelaarsaccount nodig).
3. Ga naar Systeeminstellingen > Privacy en beveiliging, scrol naar beneden en klik bij de melding over Plaintune op **Open toch**. Dit hoeft maar één keer.

## Zelf bouwen

Nodig: de Command Line Tools (`xcode-select --install`) en Python 3.8 of nieuwer.

```sh
./bouw.sh                # bouwt dist/Plaintune.app
./bouw.sh --installeer   # bouwt, vervangt de app in ~/Applications en opent hem
./bouw.sh --dmg          # maakt de installer, met Python erin (downloadt ongeveer 23 MB)
```

Testen:

```sh
python3 -m unittest discover -s tests   # server
node --test tests/*.test.mjs            # albumindeling, zoeken en vertalingen
```

## Waar staan mijn gegevens?

In `~/Library/Application Support/Plaintune`: gekozen mappen, index, afspeellijsten, favorieten en hoezen.

## Licentie

Plaintune is vrije software onder de [GNU General Public License](LICENSE), versie 3 of (naar keuze) een latere versie. Er zit geen enkele garantie op.

Meegeleverd: [mutagen](https://github.com/quodlibet/mutagen) (GPL versie 2 of later, zie `vendor/mutagen/COPYING`). In de installer zit ook [Python](https://www.python.org) van [python-build-standalone](https://github.com/astral-sh/python-build-standalone), onder de PSF-licentie.
