# Crosspointe 2026 Directory — Anki Deck

An Anki flashcard deck built from the Crosspointe Mennonite Church 2026
directory PDF, for learning everyone's names and faces.

## Download

Grab **[`Crosspointe_2026_Directory.apkg`](./Crosspointe_2026_Directory.apkg)** (4 MB).

## What's in it

**75 entries → 120 cards**, organized into subdecks:

| Subdeck | Entries |
|---|---|
| Families | 55 |
| Singles | 13 |
| Canton Anabaptist | 4 |
| Missions & Students | 3 |

Each household gets up to two cards:

1. **Adults card** — front: the family photo (62 of 75 entries have one;
   the rest show "The ___ household"); back: the adults' full names.
2. **Children card** (45 families) — front: the photo plus the parents'
   names; back: each child's name with birth year.

## Putting it on your Anki account (AnkiWeb)

1. Install [Anki desktop](https://apps.ankiweb.net/) if you don't have it.
2. Double-click the `.apkg` file (or in Anki: **File → Import**).
3. In Anki, click **Sync** (top right) and sign in with your AnkiWeb
   account — the deck and photos upload to your account.
4. On your phone, install AnkiMobile (iOS) or AnkiDroid (Android), sign in,
   and sync — the deck appears there too.

## Rebuilding

`build_deck.py` parses per-page text (`pdftotext`) and photos
(`pdfimages`) extracted from the directory PDF, then packages the deck
with [`genanki`](https://github.com/kerrickstaley/genanki). The PDF
itself is not committed since it contains the congregation's contact
details.
