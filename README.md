# Plaintune

[Nederlands](README.nl.md)

A music player for macOS that plays the music files you own. No ads, no account, no subscription.

- Plays mp3, flac, m4a/aac, ALAC, wav, aiff, ogg and opus. Other types (wma, ape, wv, dsf) are converted with ffmpeg, if you have it installed.
- Browse by album, artist and song, with search, playlists, favorites and a queue.
- Tidies up a messy library: compilations stay together, different spellings of an artist are merged and duplicate songs are hidden. Your music files are never changed.
- Finds missing album covers through iTunes and Deezer. Only the artist and album names are sent, and you can turn it off.
- In English and Dutch, following the language of your Mac.

## Installing

You need a Mac with an Apple chip (M1 or newer) and macOS 12 or newer.

1. Download the `.dmg` from the [releases page](https://github.com/MarcBoone/plaintune/releases), open it and drag Plaintune to Applications.
2. Open Plaintune. macOS will block it the first time, because the app has not been checked by Apple (that requires a paid developer account).
3. Go to System Settings > Privacy & Security, scroll down and click **Open Anyway** next to the message about Plaintune. You only do this once.

## Building it yourself

This needs the Command Line Tools (`xcode-select --install`) and Python 3.8 or newer.

```sh
./bouw.sh                # builds dist/Plaintune.app
./bouw.sh --installeer   # builds, installs to ~/Applications and opens the app
./bouw.sh --dmg          # builds the installer, with Python included (downloads about 23 MB)
```

Tests:

```sh
python3 -m unittest discover -s tests   # server
node --test tests/*.test.mjs            # album grouping, search and translations
```

The code comments and commit messages are in Dutch.

## Where is my data?

In `~/Library/Application Support/Plaintune`: chosen folders, index, playlists, favorites and covers.

## License

Plaintune is free software under the [GNU General Public License](LICENSE), version 3 or (at your option) any later version. It comes without any warranty.

It includes [mutagen](https://github.com/quodlibet/mutagen) (GPL version 2 or later, see `vendor/mutagen/COPYING`). The installer also includes [Python](https://www.python.org) from [python-build-standalone](https://github.com/astral-sh/python-build-standalone), under the PSF License.
