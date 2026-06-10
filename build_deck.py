#!/usr/bin/env python3
"""Build an Anki deck from the Crosspointe 2026 Directory PDF text/images."""
import glob
import os
import re
import random

import genanki
from PIL import Image

PAGES_DIR = "/tmp/anki/pages"
IMGS_DIR = "/tmp/anki/imgs"
MEDIA_DIR = "/tmp/anki/media"
os.makedirs(MEDIA_DIR, exist_ok=True)

HEADER_RE = re.compile(r"(CROSSPOINTE MENNONITE CHURCH|CANTON ANABAPTIST CHURCH|MISSIONS|STUDENTS)")
ADULT_LINE_RE = re.compile(r"^\s*([A-Za-z.'\- ]+?):\s+\d{3}-\d{3}-\d{4}\s*\|")
CHILD_RE = re.compile(r"([A-Za-z.'\-]+(?: [A-Za-z.'\-]+)?)\s+—\s+(\w{3}) (\d{2}), (\d{4})")
TITLE_RE = re.compile(r"^[A-Z][A-Za-z.'\-]*( |$)")


def parse_entry(lines, congregation):
    """Parse one family entry from its block of lines."""
    title = lines[0].strip()
    # Address (or "Serving in ..." line) follows the title; a school name
    # may follow the address for students. Used as a hint on photo-less cards.
    hint_lines = []
    for ln in lines[1:3]:
        s = ln.strip()
        if ":" in s or "@" in s or s.startswith("Children"):
            break
        hint_lines.append(s)
    body = "\n".join(lines[1:])
    children = []
    m = re.search(r"Children:(.*)", body, re.S)
    if m:
        for name, mon, day, year in CHILD_RE.findall(m.group(1)):
            children.append((name.strip(), year))
    # Last name = final token of the title; adults = the rest
    tokens = title.split()
    last_name = tokens[-1]
    adults = " ".join(tokens[:-1])
    single = ("&" not in title) and not children
    return {
        "title": title,
        "last_name": last_name,
        "adults": adults,
        "children": children,
        "single": single,
        "congregation": congregation,
        "hint": " — ".join(hint_lines),
    }


def split_page_entries(page_num, congregation):
    """A page may contain one or two entries (Canton/Students pages have two)."""
    path = os.path.join(PAGES_DIR, f"page_{page_num:02d}.txt")
    with open(path) as f:
        raw = [ln.rstrip() for ln in f]
    lines = [ln for ln in raw if ln.strip() and not HEADER_RE.search(ln)]
    if not lines:
        return []
    # An entry starts with a title line: a name line that is not an address,
    # phone, email, or children line. Titles directly precede an address or
    # institution line and contain no digits or '@'.
    entries = []
    current = None
    for i, ln in enumerate(lines):
        s = ln.strip()
        is_title = (
            not any(c.isdigit() for c in s)
            and "@" not in s
            and ":" not in s
            and not s.startswith("Children")
            and TITLE_RE.match(s)
            and i + 1 < len(lines)
            and (any(c.isdigit() for c in lines[i + 1]) or "Serving" in lines[i + 1])
        )
        # Only start a new entry once the current one has a phone line —
        # this keeps institution lines (e.g. "Sattler College") attached
        # to the person above them.
        has_phone = current is not None and any(ADULT_LINE_RE.match(x) for x in current)
        if is_title and (current is None or has_phone):
            if current:
                entries.append(current)
            current = [s]
        elif current is not None:
            current.append(s)
    if current:
        entries.append(current)
    return [parse_entry(e, congregation) for e in entries]


def prepare_photo(page_num, last_name):
    """Downscale the page photo and copy it into the media dir."""
    matches = sorted(glob.glob(os.path.join(IMGS_DIR, f"p{page_num:02d}-*")))
    if not matches:
        return None
    src = matches[0]
    fname = f"cp2026_p{page_num:02d}_{re.sub(r'[^A-Za-z]', '', last_name)}.jpg"
    dst = os.path.join(MEDIA_DIR, fname)
    img = Image.open(src).convert("RGB")
    img.thumbnail((640, 640))
    img.save(dst, quality=82)
    return fname


MODEL = genanki.Model(
    1607392319572,
    "Crosspointe Directory Person",
    fields=[
        {"name": "Photo"},
        {"name": "LastName"},
        {"name": "Adults"},
        {"name": "Children"},
        {"name": "Congregation"},
        {"name": "Hint"},
    ],
    templates=[
        {
            "name": "Adults",
            "qfmt": (
                "{{#Photo}}{{Photo}}<br>"
                "<div class='q'>Who is this? (adults)</div>{{/Photo}}"
                "{{^Photo}}<div class='q'>The <b>{{LastName}}</b> household"
                "<br><span class='hint'>{{Hint}}</span>"
                "<br>Who are they? (adults)</div>{{/Photo}}"
            ),
            "afmt": (
                "{{FrontSide}}<hr id='answer'>"
                "<div class='a'><b>{{Adults}} {{LastName}}</b></div>"
                "<div class='cong'>{{Congregation}}</div>"
            ),
        },
        {
            "name": "Children",
            "qfmt": (
                "{{#Children}}{{#Photo}}{{Photo}}<br>{{/Photo}}"
                "<div class='q'><b>{{Adults}} {{LastName}}</b> — who are their children?</div>"
                "{{/Children}}"
            ),
            "afmt": (
                "{{FrontSide}}<hr id='answer'>"
                "<div class='a'>{{Children}}</div>"
            ),
        },
    ],
    css="""
.card { font-family: Georgia, serif; font-size: 22px; text-align: center;
        color: #222; background-color: #fbf9f4; }
img { max-width: 95%; max-height: 420px; border-radius: 8px; }
.q { margin-top: 12px; color: #555; font-size: 19px; }
.a { margin-top: 8px; }
.cong { margin-top: 6px; font-size: 15px; color: #888; font-variant: small-caps; }
.hint { font-size: 16px; color: #977b3f; font-style: italic; }
""",
)


def main():
    page_plan = (
        [(p, "Crosspointe Mennonite Church") for p in range(3, 71)]
        + [(72, "Canton Anabaptist Church"), (73, "Canton Anabaptist Church")]
        + [(75, "Missions — serving abroad")]
        + [(77, "Students")]
    )

    decks = {}

    def get_deck(name, deck_id):
        if name not in decks:
            decks[name] = genanki.Deck(deck_id, name)
        return decks[name]

    media = []
    n_entries = n_adult_cards = n_child_cards = 0
    for page, congregation in page_plan:
        entries = split_page_entries(page, congregation)
        if not entries:
            print(f"WARNING: no entries parsed on page {page}")
            continue
        # Photos only map cleanly when a page holds a single entry
        photo_owner = entries[0]["last_name"] if len(entries) == 1 else None
        for entry in entries:
            photo = ""
            if photo_owner == entry["last_name"]:
                fname = prepare_photo(page, entry["last_name"])
                if fname:
                    photo = f'<img src="{fname}">'
                    media.append(os.path.join(MEDIA_DIR, fname))
            kids = "<br>".join(
                f"{name} ({year})" for name, year in entry["children"]
            )
            if congregation.startswith("Crosspointe"):
                sub = "Singles" if entry["single"] else "Families"
                deck_name = f"Crosspointe 2026 Directory::{sub}"
                deck_id = 2026431001 if sub == "Families" else 2026431002
            elif congregation.startswith("Canton"):
                deck_name = "Crosspointe 2026 Directory::Canton Anabaptist"
                deck_id = 2026431003
            else:
                deck_name = "Crosspointe 2026 Directory::Missions & Students"
                deck_id = 2026431004
            note = genanki.Note(
                model=MODEL,
                fields=[photo, entry["last_name"], entry["adults"], kids, congregation,
                        "" if photo else entry["hint"]],
                tags=["single" if entry["single"] else "family"],
                guid=genanki.guid_for("crosspointe2026", entry["title"]),
            )
            get_deck(deck_name, deck_id).add_note(note)
            n_entries += 1
            n_adult_cards += 1
            if kids:
                n_child_cards += 1
            print(f"p{page:02d} [{deck_name.split('::')[1]}] {entry['title']}"
                  + (f" | kids: {len(entry['children'])}" if entry["children"] else "")
                  + ("" if photo else " | NO PHOTO"))

    pkg = genanki.Package(list(decks.values()))
    pkg.media_files = media
    out = "/tmp/anki/Crosspointe_2026_Directory.apkg"
    pkg.write_to_file(out)
    print(f"\n{n_entries} entries -> {n_adult_cards} adult cards + {n_child_cards} children cards")
    print(f"Wrote {out} ({os.path.getsize(out) / 1e6:.1f} MB), {len(media)} photos")


if __name__ == "__main__":
    main()
