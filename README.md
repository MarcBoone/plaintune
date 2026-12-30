# Mijn Muziek

Een muziekspeler voor macOS die je eigen, lokale muziekbibliotheek afspeelt. Zonder reclame en zonder account.

- Speelt mp3, flac, m4a/aac, ALAC, wav, aiff, ogg en opus. Andere soorten (wma, ape, wv, dsf) worden omgezet met ffmpeg, als dat is geïnstalleerd.
- Bladeren op album, artiest en nummer, met zoeken, afspeellijsten, favorieten en een wachtrij.
- Deelt een rommelige bibliotheek slim in: verzamelalbums blijven heel, schrijfwijzen van artiesten worden samengevoegd en dubbele nummers verborgen. Je muziekbestanden worden nooit gewijzigd.
- Zoekt ontbrekende albumhoezen op via iTunes en Deezer. Daarbij worden alleen de namen van artiest en album verstuurd; dit is uit te zetten.

## Bouwen

Nodig: een Mac met Apple-chip (M1 of nieuwer), macOS 12+, Python 3.8+ en de Command Line Tools (`xcode-select --install`).

```sh
./bouw.sh                # bouwt dist/Mijn Muziek.app
./bouw.sh --installeer   # bouwt, vervangt de app in ~/Applications en opent hem
```

## Testen

```sh
python3 -m unittest discover -s tests   # server
node --test tests/*.test.mjs            # albumindeling en zoeken
```

## Waar staan mijn gegevens?

In `~/Library/Application Support/Mijn Muziek`: gekozen mappen, index, afspeellijsten, favorieten en hoezen. Die horen niet in deze repository.

## Licentie van meegeleverde code

`vendor/mutagen` is [mutagen](https://github.com/quodlibet/mutagen) 1.48.1, onder de GPL versie 2 of later (zie `vendor/mutagen/COPYING`). Wie de app verspreidt met mutagen erin, moet zich aan die voorwaarden houden.
