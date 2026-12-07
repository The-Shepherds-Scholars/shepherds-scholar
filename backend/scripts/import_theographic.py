"""Import every person and event named in the Bible from Theographic Bible Metadata.

    python -m scripts.import_theographic            # downloads the data from GitHub
    python -m scripts.import_theographic data/theo  # or reads people.json etc. from a folder

Source: https://github.com/robertrouse/theographic-bible-metadata by Robert Rouse, licensed CC BY-SA
4.0. The site credits it on every person and event, and on the Sources page. Data built from it
(the exported people and events files) is shared under the same license.

Run by the "Weekly data" and "Migrate database" workflows. Safe to re-run: people and events are
matched by Theographic's id (source_ref), and their verses, people, and places are replaced.

What is kept, and what is left out on purpose:
  * People: name, other names, how many verses name them, the verses (up to MAX_PASSAGES ranges),
    and a short line saying who they are, built from Theographic's parents and spouses ("Son of
    Jesse"), for telling apart people who share a name.
  * Not Easton's Bible Dictionary (1897), which Theographic includes. It was written by a
    Presbyterian minister, and some entries go against Catholic teaching. People link to the
    Catholic Encyclopedia (1913) instead, where a match was checked by hand.
  * Catholic corrections from scripts/catholic_reference.py, applied on every import: a few names
    (Theographic's "James (Brother of Jesus)"), parent links the Church doesn't accept, the
    Catholic Encyclopedia links, and chapters of the deuterocanonical books that name people.
  * Events: title, verses, the people in them, and the map places they happened at (matched by
    OpenBible.info id, which both datasets use).
  * No dates. Theographic dates by a 17th-century chronology (Creation in 4003 BC). Events are
    ordered by where they start in the Bible instead (bible_order), in the order of the 73-book
    Catholic Bible, so events from scripts.seed_deuterocanon fall in between.
  * Theographic covers the 66 books of the Protestant Bible. Chapters of the deuterocanonical books
    are added to its people from scripts/catholic_reference.py, and the people and events found only
    in those books come from scripts/seed_deuterocanon.py.

Hand-written fields are never overwritten: description, wikidata_id, attested_outside_scripture,
notes_status, and the artwork. Those belong to scripts/seed_evidence.py and the people images import.
"""

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from sqlalchemy import Connection, text

from scripts import catholic_reference as catholic

BASE_URL = "https://raw.githubusercontent.com/robertrouse/theographic-bible-metadata/master/json"
FILES = ("people", "events", "verses", "places")
USER_AGENT = "ShepherdsScholarBot/1.0 (https://github.com/The-Shepherds-Scholars/shepherds-scholar)"
MAX_PASSAGES = 30  # verse ranges kept per person; the rest are counted in verse_count
MAX_EVENT_PASSAGES = 12
SOURCE_URL = "https://theographic.netlify.app"

OSIS_TO_CODE = {
    "Gen": "GEN", "Exod": "EXO", "Lev": "LEV", "Num": "NUM", "Deut": "DEU", "Josh": "JOS", "Judg": "JDG",
    "Ruth": "RUT", "1Sam": "1SA", "2Sam": "2SA", "1Kgs": "1KI", "2Kgs": "2KI", "1Chr": "1CH", "2Chr": "2CH",
    "Ezra": "EZR", "Neh": "NEH", "Esth": "EST", "Job": "JOB", "Ps": "PSA", "Prov": "PRO", "Eccl": "ECC",
    "Song": "SNG", "Isa": "ISA", "Jer": "JER", "Lam": "LAM", "Ezek": "EZK", "Dan": "DAN", "Hos": "HOS",
    "Joel": "JOL", "Amos": "AMO", "Obad": "OBA", "Jonah": "JON", "Mic": "MIC", "Nah": "NAM", "Hab": "HAB",
    "Zeph": "ZEP", "Hag": "HAG", "Zech": "ZEC", "Mal": "MAL", "Matt": "MAT", "Mark": "MRK", "Luke": "LUK",
    "John": "JHN", "Acts": "ACT", "Rom": "ROM", "1Cor": "1CO", "2Cor": "2CO", "Gal": "GAL", "Eph": "EPH",
    "Phil": "PHP", "Col": "COL", "1Thess": "1TH", "2Thess": "2TH", "1Tim": "1TI", "2Tim": "2TI",
    "Titus": "TIT", "Phlm": "PHM", "Heb": "HEB", "Jas": "JAS", "1Pet": "1PE", "2Pet": "2PE", "1John": "1JN",
    "2John": "2JN", "3John": "3JN", "Jude": "JUD", "Rev": "REV",
}
OSIS_REF = re.compile(r"([1-3]?[A-Za-z]+)\.(\d+)\.(\d+)$")
OPENBIBLE_ID = re.compile(r"/geo/ancient/([a-z0-9]+)")

Verse = tuple[str, int, int]  # (book code, chapter, verse)


@dataclass
class Passage:
    book: str
    c1: int
    v1: int | None  # None: the whole chapter
    c2: int | None = None  # None with v2 None: a single verse
    v2: int | None = None

    @property
    def key(self) -> tuple:
        return (self.book, self.c1, self.v1 or 0, self.c2 or 0, self.v2 or 0)


@dataclass
class Person:
    ref: str
    slug: str
    name: str
    alternate_names: list[str]
    known_for: str | None
    catholic_encyclopedia_id: str | None
    verse_count: int
    passages: list[Passage] = field(default_factory=list)


@dataclass
class Event:
    ref: str
    slug: str
    title: str
    first_verse: Verse | None  # where the event starts; save() turns it into bible_order
    passages: list[Passage] = field(default_factory=list)
    people: list[str] = field(default_factory=list)  # person refs
    places: list[str] = field(default_factory=list)  # OpenBible ids


# ------------------------------------------------------------------ parsing (no network)

def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("’", "").replace("'", "")).strip("-")[:100] or "item"


def _list(value) -> list:
    """Theographic list fields come as lists, a single value, or a comma-separated string."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [x.strip() for x in str(value).split(",") if x.strip()]


def known_for(f: dict, names: dict[str, str], skip: set[str]) -> str | None:
    """'Son of Jesse', 'Daughter of Saul', 'Wife of Uriah', from Theographic's family links. `names`
    maps Theographic record ids to plain names; `skip` holds record ids whose link isn't used."""
    gender = (f.get("gender") or "").lower()
    for field, word in (("father", None), ("mother", None), ("partners", "spouse")):
        found = [names[r] for r in _list(f.get(field)) if r in names and r not in skip]
        if not found:
            continue
        if word == "spouse":
            return f"{'Wife' if gender == 'female' else 'Husband' if gender == 'male' else 'Spouse'} of {found[0]}"
        return f"{'Son' if gender == 'male' else 'Daughter' if gender == 'female' else 'Child'} of {found[0]}"
    return None


def verse_index(verses: list[dict]) -> tuple[dict[str, Verse], dict[Verse, int]]:
    """Map Theographic verse ids to (book, chapter, verse), and each verse to its place in the Bible."""
    by_id: dict[str, Verse] = {}
    for r in verses:
        m = OSIS_REF.match((r.get("fields") or {}).get("osisRef") or "")
        if m and m.group(1) in OSIS_TO_CODE:
            by_id[r["id"]] = (OSIS_TO_CODE[m.group(1)], int(m.group(2)), int(m.group(3)))
    order = {v: i for i, v in enumerate(sorted(by_id.values(), key=lambda v: (
        list(OSIS_TO_CODE.values()).index(v[0]), v[1], v[2])))}
    return by_id, order


def ranges(verses: list[Verse], order: dict[Verse, int]) -> list[Passage]:
    """Group verses into passages of back-to-back verses, in Bible order."""
    out: list[Passage] = []
    last: Verse | None = None
    for v in sorted(set(verses), key=lambda v: order.get(v, 0)):
        if out and last and v[0] == last[0] and order.get(v) == order.get(last, -2) + 1:
            out[-1].c2, out[-1].v2 = v[1], v[2]
        else:
            out.append(Passage(v[0], v[1], v[2]))
        last = v
    return out


def _unique_slugs(items: list[tuple[str, str]]) -> dict[str, str]:
    """(ref, base slug) pairs to ref -> slug. A slug shared by several items gets the ref's number."""
    counts: dict[str, int] = {}
    for _, base in items:
        counts[base] = counts.get(base, 0) + 1
    out = {}
    for ref, base in items:
        number = re.sub(r"\D", "", ref) or slugify(ref)
        out[ref] = base if counts[base] == 1 else f"{base}-{number}"
    return out


def other_names(name: str, names: list[str], limit: int = 10) -> list[str]:
    """Capitalized, distinct other names. Theographic also lists titles in lowercase ("root",
    "master") and the same name in capitals ("JESUS"); those are left out."""
    seen = {name.lower()}
    out = []
    for n in names:
        n = n.strip()
        if n and n[0].isupper() and not n.isupper() and n.lower() not in seen:
            seen.add(n.lower())
            out.append(n[:120])
    return out[:limit]


def parse_people(people: list[dict], verse_ids: dict[str, Verse], order: dict[Verse, int]) -> tuple[list[Person], dict[str, str]]:
    """People, and a map from Theographic record id to person ref (for events)."""
    rows = [r for r in people if (r.get("fields") or {}).get("personLookup")]
    title = {r["fields"]["personLookup"]: catholic.NAMES.get(r["fields"]["personLookup"])
             or r["fields"].get("displayTitle") or r["fields"].get("name") or r["fields"]["personLookup"]
             for r in rows}
    slugs = _unique_slugs([(r["fields"]["personLookup"], slugify(title[r["fields"]["personLookup"]])) for r in rows])
    plain_names = {r["id"]: r["fields"].get("name") or title[r["fields"]["personLookup"]] for r in rows}
    ref_to_record = {r["fields"]["personLookup"]: r["id"] for r in rows}
    out, record_to_ref = [], {}
    for r in rows:
        f = r["fields"]
        ref = f["personLookup"]
        name = title[ref][:200]
        alt = other_names(name, _list(f.get("alsoCalled")) + _list(f.get("surname")))
        verses = [verse_ids[v] for v in _list(f.get("verses")) if v in verse_ids]
        skip = {ref_to_record[x] for x in catholic.NOT_PARENTS.get(ref, ()) if x in ref_to_record}
        out.append(Person(
            ref=ref[:80], slug=slugs[ref], name=name, alternate_names=alt,
            known_for=known_for(f, plain_names, skip),
            catholic_encyclopedia_id=catholic.CATHOLIC_ENCYCLOPEDIA.get(ref),
            verse_count=int(f.get("verseCount") or len(verses) or 0),
            passages=ranges(verses, order)[:MAX_PASSAGES]
            + [Passage(book, chapter, None) for book, chapter in catholic.DEUTEROCANON_CHAPTERS.get(ref, [])],
        ))
        record_to_ref[r["id"]] = ref
    return out, record_to_ref


def parse_events(events: list[dict], verse_ids: dict[str, Verse], order: dict[Verse, int],
                 person_refs: dict[str, str], place_ids: dict[str, str]) -> list[Event]:
    rows = [r for r in events if (r.get("fields") or {}).get("title")]
    slugs = _unique_slugs([(str(r["fields"].get("eventID") or r["id"]), slugify(r["fields"]["title"])) for r in rows])
    out = []
    for r in rows:
        f = r["fields"]
        ref = str(f.get("eventID") or r["id"])
        verses = [verse_ids[v] for v in _list(f.get("verses")) if v in verse_ids]
        out.append(Event(
            ref=ref[:20], slug=slugs[ref], title=f["title"][:200], first_verse=first_verse(f.get("verseSort")),
            passages=ranges(verses, order)[:MAX_EVENT_PASSAGES],
            people=list(dict.fromkeys(person_refs[p] for p in _list(f.get("participants")) if p in person_refs)),
            places=list(dict.fromkeys(place_ids[p] for p in _list(f.get("locations")) if p in place_ids)),
        ))
    return out


def first_verse(verse_sort) -> Verse | None:
    """Theographic's verseSort (BBCCCVVV, books numbered 1-66 in Protestant order) as a verse."""
    s = str(verse_sort or "")
    if len(s) != 8 or not s.isdigit() or not 1 <= int(s[:2]) <= len(OSIS_TO_CODE):
        return None
    return list(OSIS_TO_CODE.values())[int(s[:2]) - 1], int(s[2:5]), int(s[5:])


def bible_order(sort_orders: dict[str, int], verse: Verse | None) -> int | None:
    """A number that sorts events by where they start in the Catholic Bible."""
    if verse is None or verse[0] not in sort_orders:
        return None
    return sort_orders[verse[0]] * 1_000_000 + verse[1] * 1000 + verse[2]


def place_openbible_ids(places: list[dict]) -> dict[str, str]:
    """Theographic place record id -> OpenBible.info id, the id the map's places use."""
    out = {}
    for r in places:
        m = OPENBIBLE_ID.search((r.get("fields") or {}).get("openBibleUri") or "")
        if m:
            out[r["id"]] = m.group(1)
    return out


def parse(data: dict[str, list[dict]]) -> tuple[list[Person], list[Event]]:
    verse_ids, order = verse_index(data["verses"])
    people, person_refs = parse_people(data["people"], verse_ids, order)
    events = parse_events(data["events"], verse_ids, order, person_refs, place_openbible_ids(data["places"]))
    return people, events


# ------------------------------------------------------------------ loading

def load(folder: str | None) -> dict[str, list[dict]]:
    if folder:
        return {name: json.loads((Path(folder) / f"{name}.json").read_text(encoding="utf-8")) for name in FILES}
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=180, follow_redirects=True) as client:
        out = {}
        for name in FILES:
            r = client.get(f"{BASE_URL}/{name}.json")
            r.raise_for_status()
            out[name] = r.json()
        return out


# ------------------------------------------------------------------ database

def _label(books: dict[str, str], p: Passage) -> str:
    name = books[p.book]
    if name == "Psalms" and (p.c2 is None or p.c2 == p.c1):
        name = "Psalm"
    if p.v1 is None:
        return f"{name} {p.c1}"
    if p.c2 is None:
        return f"{name} {p.c1}:{p.v1}"
    if p.c2 == p.c1:
        return f"{name} {p.c1}:{p.v1}–{p.v2}"
    return f"{name} {p.c1}:{p.v1}–{p.c2}:{p.v2}"


def save_passages(conn: Connection, passages: list[Passage]) -> dict[tuple, object]:
    """Insert any passages not stored yet (versification 'hebrew', like the OpenBible import) and
    return their ids by key."""
    books = dict(conn.execute(text("SELECT code, name FROM canon_books")).all())
    wanted = {p.key: p for p in passages if p.book in books}
    existing = {
        (r.book_code, r.chapter_start, r.verse_start or 0, r.chapter_end or 0, r.verse_end or 0): r.id
        for r in conn.execute(text("""SELECT id, book_code, chapter_start, verse_start, chapter_end, verse_end
                                       FROM scripture_passages WHERE versification = 'hebrew'"""))
    }
    new = [p for k, p in wanted.items() if k not in existing]
    if new:
        conn.execute(text("""
            INSERT INTO scripture_passages (book_code, chapter_start, verse_start, chapter_end, verse_end,
                                            versification, canonical_reference)
            VALUES (:b, :c1, :v1, :c2, :v2, 'hebrew', :label)
            ON CONFLICT DO NOTHING
        """), [{"b": p.book, "c1": p.c1, "v1": p.v1, "c2": p.c2, "v2": p.v2, "label": _label(books, p)} for p in new])
        for r in conn.execute(text("""SELECT id, book_code, chapter_start, verse_start, chapter_end, verse_end
                                       FROM scripture_passages WHERE versification = 'hebrew'""")):
            existing[(r.book_code, r.chapter_start, r.verse_start or 0, r.chapter_end or 0, r.verse_end or 0)] = r.id
    return existing


def save(conn: Connection, people: list[Person], events: list[Event]) -> dict[str, int]:
    passage_ids = save_passages(conn, [p for x in [*people, *events] for p in x.passages])
    sort_orders = dict(conn.execute(text("SELECT code, sort_order FROM canon_books")).all())

    # ---- people
    if people:
        conn.execute(text("""
            INSERT INTO people (slug, name, alternate_names, known_for, catholic_encyclopedia_id, verse_count,
                                data_source, source_ref)
            VALUES (:slug, :name, :alternate_names, :known_for, :catholic_encyclopedia_id, :verse_count,
                    'theographic', :ref)
            ON CONFLICT (data_source, source_ref) WHERE source_ref IS NOT NULL DO UPDATE SET
                slug = EXCLUDED.slug, name = EXCLUDED.name, alternate_names = EXCLUDED.alternate_names,
                known_for = EXCLUDED.known_for, catholic_encyclopedia_id = EXCLUDED.catholic_encyclopedia_id,
                verse_count = EXCLUDED.verse_count
        """), [{k: v for k, v in p.__dict__.items() if k != "passages"} for p in people])
    person_ids = dict(conn.execute(text("SELECT source_ref, id FROM people WHERE data_source = 'theographic'")).all())
    conn.execute(text("DELETE FROM person_passages WHERE person_id IN (SELECT id FROM people WHERE data_source = 'theographic')"))
    in_catholic_order = lambda x: (sort_orders.get(x.book, 999), x.c1, x.v1 or 0)
    rows = [{"person": person_ids[p.ref], "passage": passage_ids[x.key], "sort": i}
            for p in people for i, x in enumerate(sorted(p.passages, key=in_catholic_order)) if x.key in passage_ids]
    if rows:
        conn.execute(text("INSERT INTO person_passages (person_id, passage_id, sort_order) VALUES (:person, :passage, :sort)"), rows)

    # ---- events (published: they report what the Bible narrates, with its verses)
    if events:
        conn.execute(text("""
            INSERT INTO events (slug, title, summary, era_id, status, data_source, source_ref, bible_order)
            VALUES (:slug, :title, NULL, NULL, 'published', 'theographic', :ref, :bible_order)
            ON CONFLICT (data_source, source_ref) WHERE source_ref IS NOT NULL DO UPDATE SET
                slug = EXCLUDED.slug, title = EXCLUDED.title, bible_order = EXCLUDED.bible_order
        """), [{"slug": e.slug, "title": e.title, "ref": e.ref, "bible_order": bible_order(sort_orders, e.first_verse)}
              for e in events])
    event_ids = dict(conn.execute(text("SELECT source_ref, id FROM events WHERE data_source = 'theographic'")).all())
    place_ids = dict(conn.execute(text("SELECT source_ref, id FROM places WHERE source_ref IS NOT NULL")).all())
    for table in ("event_passages", "event_people", "event_places"):
        conn.execute(text(f"DELETE FROM {table} WHERE event_id IN (SELECT id FROM events WHERE data_source = 'theographic')"))
    links = {
        "event_passages": ("INSERT INTO event_passages (event_id, passage_id, sort_order) VALUES (:event, :x, :i)",
                           [{"event": event_ids[e.ref], "x": passage_ids[p.key], "i": i}
                            for e in events for i, p in enumerate(e.passages) if p.key in passage_ids]),
        "event_people": ("INSERT INTO event_people (event_id, person_id) VALUES (:event, :x)",
                         [{"event": event_ids[e.ref], "x": person_ids[r]} for e in events for r in e.people if r in person_ids]),
        "event_places": ("INSERT INTO event_places (event_id, place_id, stop_order) VALUES (:event, :x, :i)",
                         [{"event": event_ids[e.ref], "x": place_ids[r], "i": i}
                          for e in events for i, r in enumerate(e.places) if r in place_ids]),
    }
    for sql, link_rows in links.values():
        if link_rows:
            conn.execute(text(sql), link_rows)

    # ---- remove what Theographic no longer lists, unless a person wrote evidence for it
    removed_events = conn.execute(text("""
        DELETE FROM events e WHERE e.data_source = 'theographic' AND NOT (e.source_ref = ANY(:keep))
          AND NOT EXISTS (SELECT 1 FROM claims c WHERE c.event_id = e.id)
    """), {"keep": [e.ref for e in events]}).rowcount
    removed_people = conn.execute(text("""
        DELETE FROM people p WHERE p.data_source = 'theographic' AND NOT (p.source_ref = ANY(:keep))
          AND NOT EXISTS (SELECT 1 FROM person_artifacts x WHERE x.person_id = p.id)
          AND NOT EXISTS (SELECT 1 FROM person_sources x WHERE x.person_id = p.id)
          AND NOT EXISTS (SELECT 1 FROM event_people x WHERE x.person_id = p.id)
    """), {"keep": [p.ref for p in people]}).rowcount
    return {
        "people": len(people), "events": len(events), "person_verse_links": len(rows),
        **{table: len(link_rows) for table, (_, link_rows) in links.items()},
        "removed_people": removed_people, "removed_events": removed_events,
    }


def main() -> None:
    from app.core.database import engine

    data = load(sys.argv[1] if len(sys.argv) > 1 else None)
    people, events = parse(data)
    if len(people) < 1000 or len(events) < 100:
        sys.exit(f"Theographic returned only {len(people)} people and {len(events)} events; not saving.")
    with engine.begin() as conn:
        print(save(conn, people, events))


if __name__ == "__main__":
    main()
