"""People and events: the Theographic import, the hand-picked evidence, the API, and the export.

The first tests need no database. The rest use the test database, like the other database tests.
"""

import json
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.database import get_conn
from app.main import app
from app.services import people as people_service
from scripts import import_theographic as theo
from scripts import seed_evidence
from scripts.export_static_data import export
from scripts.import_people_images import image_files
from scripts.seed_artifacts import ARTIFACTS
from scripts.seed_artifacts import seed as seed_artifacts
from scripts.seed_places import seed as seed_places


def _verse(rec, osis):
    return {"id": rec, "fields": {"osisRef": osis}}


# A tiny Theographic: two people named Hezekiah, Pontius Pilate, Caiaphas, Jesus, and two events.
DATA = {
    "verses": [
        _verse("v1", "Matt.27.1"), _verse("v2", "Matt.27.2"), _verse("v3", "Matt.27.3"),
        _verse("v4", "John.18.13"), _verse("v5", "2Kgs.18.1"), _verse("v6", "1Chr.3.23"),
        _verse("v7", "Ps.23.1"), _verse("v8", "Ps.23.2"), _verse("v9", "Ps.24.1"),
    ],
    "people": [
        {"id": "p1", "fields": {"personLookup": "pilate_2365", "displayTitle": "Pontius Pilate", "name": "Pontius",
                                "alsoCalled": "Pilate", "verseCount": 54, "verses": ["v2", "v1", "v3"],
                                "dictText": ["Governor of [Judea](/place/judea).", "Second paragraph."]}},
        {"id": "p2", "fields": {"personLookup": "caiaphas_532", "displayTitle": "Caiaphas", "verseCount": 9,
                                "verses": ["v4"]}},
        {"id": "p3", "fields": {"personLookup": "hezekiah_1512", "displayTitle": "Hezekiah", "verseCount": 116,
                                "alsoCalled": "Ezekias", "verses": ["v5"]}},
        {"id": "p4", "fields": {"personLookup": "hezekiah_1514", "displayTitle": "Hezekiah", "verseCount": 2,
                                "verses": ["v6"]}},
        {"id": "p5", "fields": {"personLookup": "jesus_905", "displayTitle": "Jesus Christ", "verseCount": 1831,
                                "alsoCalled": "Lord,root,JESUS,Messiah,Messiah", "verses": ["v1", "v7", "v8", "v9"]}},
    ],
    "events": [
        {"id": "e1", "fields": {"eventID": 459, "title": "Crucifixion and Burial", "verseSort": "40027001",
                                "verses": ["v1", "v2"], "participants": ["p5", "p1", "nobody"], "locations": ["pl1"]}},
        {"id": "e2", "fields": {"eventID": 226, "title": "Reign of Hezekiah", "verseSort": "12018001",
                                "verses": ["v5"], "participants": ["p3"]}},
    ],
    "places": [{"id": "pl1", "fields": {"openBibleUri": "https://www.openbible.info/geo/ancient/a15257a"}}],
}


# ------------------------------------------------------------------ no database

def test_parse_groups_verses_names_people_and_links_events():
    people, events = theo.parse(DATA)
    by = {p.ref: p for p in people}
    pilate = by["pilate_2365"]
    assert pilate.slug == "pontius-pilate" and pilate.name == "Pontius Pilate" and pilate.alternate_names == ["Pilate"]
    assert pilate.passages == [theo.Passage("MAT", 27, 1, 27, 3)]  # back-to-back verses become one range
    assert pilate.known_for is None  # no family links in this data; Easton's text isn't used
    assert pilate.catholic_encyclopedia_id == "12083c"
    # Hezekiah gets Sirach 48 (which names him) from the Catholic additions, after his own verses.
    assert by["hezekiah_1512"].passages == [theo.Passage("2KI", 18, 1), theo.Passage("SIR", 48, None)]
    # People who share a name get their Theographic number in the slug.
    assert {by["hezekiah_1512"].slug, by["hezekiah_1514"].slug} == {"hezekiah-1512", "hezekiah-1514"}
    assert by["caiaphas_532"].slug == "caiaphas"
    # Titles in lowercase, the name in capitals, and repeats are left out.
    assert by["jesus_905"].alternate_names == ["Lord", "Messiah"]
    # In this small Bible, Psalm 23:2 and 24:1 are next to each other, so they join across chapters.
    assert by["jesus_905"].passages == [theo.Passage("PSA", 23, 1, 24, 1), theo.Passage("MAT", 27, 1)]

    crucifixion = next(e for e in events if e.ref == "459")
    assert crucifixion.slug == "crucifixion-and-burial" and crucifixion.first_verse == ("MAT", 27, 1)
    assert theo.bible_order({"MAT": 47}, crucifixion.first_verse) == 47_027_001
    assert crucifixion.people == ["jesus_905", "pilate_2365"]  # unknown participants dropped
    assert crucifixion.places == ["a15257a"]  # the map's Jerusalem, by OpenBible id


def test_catholic_corrections_to_theographic():
    from scripts import catholic_reference as catholic
    rec = lambda r, ref, **f: {"id": r, "fields": {"personLookup": ref, "verses": [], **f}}
    people, _ = theo.parse({"verses": [], "events": [], "places": [], "people": [
        rec("m", "mary_1938", displayTitle="Mary (Mother of Jesus)", name="Mary", gender="Female", father=["h"]),
        rec("h", "heli_1484", displayTitle="Heli", name="Heli", gender="Male"),
        rec("j", "joseph_1715", displayTitle="Joseph (Mary's Husband)", name="Joseph", gender="Male", father=["jc"]),
        rec("jc", "jacob_1", displayTitle="Jacob", name="Jacob", gender="Male"),
        rec("x", "jesus_905", displayTitle="Jesus Christ", name="Jesus", gender="Male", father=["j"], mother=["m"]),
        rec("ja", "james_719", displayTitle="James (Brother of Jesus)", name="James", gender="Male", father=["j"], mother=["m"]),
        rec("b", "bathsheba_1", displayTitle="Bathsheba", name="Bathsheba", gender="Female", partners=["u"]),
        rec("u", "uriah_1", displayTitle="Uriah", name="Uriah", gender="Male"),
    ]})
    by = {p.ref: p for p in people}
    james = by["james_719"]
    assert james.name == "James (brother of the Lord)" and james.slug == "james-brother-of-the-lord"
    assert james.known_for is None  # not "Son of Joseph": the Church teaches Mary remained a virgin
    assert by["jesus_905"].known_for == "Son of Mary"  # Joseph was his foster father
    assert by["mary_1938"].known_for is None  # not "Daughter of Heli"
    assert by["joseph_1715"].name == "Joseph (husband of Mary)" and by["joseph_1715"].known_for == "Son of Jacob"
    assert by["bathsheba_1"].known_for == "Wife of Uriah"
    # The hand-checked data is well formed. Douay-Rheims chapter counts for the books it uses:
    last = {"SIR": 51, "WIS": 19, "BAR": 6, "TOB": 14, "JDT": 16, "EST": 16, "DAN": 14, "1MA": 16, "2MA": 15}
    for ref, chapters in catholic.DEUTEROCANON_CHAPTERS.items():
        assert all(1 <= c <= last[b] for b, c in chapters), ref
    assert all(re.fullmatch(r"[0-9]{5}[a-z]", x) for x in catholic.CATHOLIC_ENCYCLOPEDIA.values())


def test_other_names_and_known_for():
    assert theo.other_names("Jesus", ["Lord", "lord", "JESUS", "root", "Jesus", "Christ"]) == ["Lord", "Christ"]
    assert people_service.known_for(None, "The son of Omri. He reigned long.") == "The son of Omri."
    assert people_service.known_for("Short.", "ignored") == "Short."
    long = "word " * 40
    assert people_service.known_for(None, long).endswith("…") and len(people_service.known_for(None, long)) <= 101
    assert people_service.known_for(None, None) is None


def test_hand_picked_evidence_points_at_real_rows():
    artifacts = {a["slug"]: a for a in ARTIFACTS}
    sources = {s["slug"] for s in seed_evidence.SOURCES}
    roles = {"states", "supports", "contextualizes", "challenges", "discusses"}
    for ref, p in seed_evidence.PEOPLE.items():
        assert p["attested"] in {"yes", "partial", "no", "unassessed"}, ref
        assert p["wikidata_id"] is None or p["wikidata_id"].startswith("Q"), ref
        for slug, role, _ in p["artifacts"]:
            assert slug in artifacts and role in roles, (ref, slug)
            if role in {"states", "supports"}:  # the database rule, checked here too
                assert artifacts[slug]["authenticity"] == "accepted" and artifacts[slug].get("context", "biblical") == "biblical"
        for slug, role, _, _ in p["sources"]:
            assert slug in sources and role in roles, (ref, slug)
    claim_slugs = [c["slug"] for cs in seed_evidence.EVENTS.values() for c in cs]
    assert len(claim_slugs) == len(set(claim_slugs))
    for cs in seed_evidence.EVENTS.values():
        for c in cs:
            assert c["sources"] or c["artifacts"], c["slug"]  # every statement has evidence
            assert all(s in sources for s, *_ in c["sources"]) and all(a in artifacts for a, *_ in c["artifacts"])


def test_image_files_takes_the_first_image():
    entities = {"Q1": {"claims": {"P18": [{"mainsnak": {"datavalue": {"value": "Pilate_medal.svg"}}},
                                          {"mainsnak": {"datavalue": {"value": "Other.jpg"}}}]}},
                "Q2": {"claims": {}}}
    assert image_files(entities) == {"Q1": "Pilate medal.svg"}


# ------------------------------------------------------------------ database

def _load(conn):
    seed_places(conn)
    seed_artifacts(conn)
    people, events = theo.parse(DATA)
    report = theo.save(conn, people, events)
    return report, seed_evidence.seed(conn)


def test_import_is_repeatable_and_keeps_hand_written_fields(conn):
    report, _ = _load(conn)
    assert report["people"] == 5 and report["events"] == 2 and report["event_places"] == 1
    conn.execute(text("UPDATE people SET description = 'Kept.' WHERE source_ref = 'caiaphas_532'"))
    people, events = theo.parse(DATA)
    theo.save(conn, people, events)  # again: no duplicates, hand-written text kept
    assert conn.execute(text("SELECT count(*) FROM people")).scalar_one() == 5
    assert conn.execute(text("SELECT description FROM people WHERE slug = 'caiaphas'")).scalar_one() == "Kept."
    assert conn.execute(text("SELECT count(*) FROM person_passages")).scalar_one() == 7  # with Sirach 48
    assert conn.execute(text("""SELECT sp.canonical_reference FROM person_passages pp
                                JOIN scripture_passages sp ON sp.id = pp.passage_id JOIN people p ON p.id = pp.person_id
                                WHERE p.slug = 'hezekiah-1512' ORDER BY pp.sort_order""")).scalars().all() == ["2 Kings 18:1", "Sirach 48"]
    assert conn.execute(text("""SELECT canonical_reference FROM scripture_passages
                                WHERE book_code = 'PSA' AND chapter_start = 23""")).scalar_one() == "Psalms 23:1–24:1"


def test_people_no_longer_listed_are_removed_unless_they_have_evidence(conn):
    _load(conn)
    people, events = theo.parse({**DATA, "people": DATA["people"][:1], "events": []})
    report = theo.save(conn, people, events)
    left = set(conn.execute(text("SELECT source_ref FROM people")).scalars())
    # Pilate is still listed; Caiaphas and Hezekiah have evidence, so they stay; the other Hezekiah goes.
    assert {"pilate_2365", "caiaphas_532", "hezekiah_1512"} <= left and "hezekiah_1514" not in left
    assert report["removed_events"] == 0  # both events have hand-written statements


def test_seed_evidence_attaches_finds_texts_and_statements(conn):
    _, report = _load(conn)
    assert report["people"] == 4 and report["claims"] == 3  # only the people and events in DATA
    pilate = people_service.get_person(conn, "pontius-pilate")
    assert pilate.attested_outside_scripture == "yes" and pilate.wikidata_id == "Q17131"
    assert [a.slug for a in pilate.artifacts] == ["pilate-stone"]
    assert {s.title for s in pilate.sources} == {"Annals", "Antiquities of the Jews", "The Jewish War", "On the Embassy to Gaius"}
    assert pilate.events[0].slug == "crucifixion-and-burial"
    assert pilate.source_url == "https://theographic.netlify.app/person/pilate_2365"
    seed_evidence.seed(conn)  # repeatable
    assert conn.execute(text("SELECT count(*) FROM person_artifacts")).scalar_one() == 5


def test_only_accepted_biblical_finds_can_support_a_person(conn):
    _load(conn)
    for slug, role in [("james-ossuary", "supports"), ("nestorian-stele", "states")]:
        with pytest.raises(DBAPIError, match="Only an accepted artifact"):
            with conn.begin_nested():
                conn.execute(text("""INSERT INTO person_artifacts (person_id, artifact_id, evidence_role)
                                     SELECT p.id, a.id, :r FROM people p, artifacts a
                                     WHERE p.slug = 'caiaphas' AND a.slug = :s"""), {"s": slug, "r": role})
    # A find used as evidence for a person can't quietly become "debated".
    with pytest.raises(DBAPIError, match="is used as evidence"):
        with conn.begin_nested():
            conn.execute(text("UPDATE artifacts SET authenticity = 'debated' WHERE slug = 'pilate-stone'"))


def test_api_and_export_show_people_events_and_evidence(conn, tmp_path):
    _load(conn)
    counts = export(conn, tmp_path)
    assert counts["people"] == 5 and counts["events"] == 2
    app.dependency_overrides[get_conn] = lambda: conn
    try:
        client = TestClient(app)
        listed = client.get("/api/v1/people").json()
        assert json.loads((tmp_path / "people.json").read_text()) == listed
        # People with evidence come first, then by how often the Bible names them.
        assert [p["slug"] for p in listed] == ["jesus-christ", "hezekiah-1512", "pontius-pilate", "caiaphas", "hezekiah-1514"]
        assert json.loads((tmp_path / "people" / "caiaphas.json").read_text()) == client.get("/api/v1/people/caiaphas").json()
        pilate = client.get("/api/v1/people/pontius-pilate").json()
        assert pilate["catholic_encyclopedia_url"] == "https://www.newadvent.org/cathen/12083c.htm"
        assert "dictionary_text" not in pilate
        event = client.get("/api/v1/events/crucifixion-and-burial").json()
        assert json.loads((tmp_path / "events" / "crucifixion-and-burial.json").read_text()) == event
        assert event["date_label"] is None  # imported events have no dates
        assert event["places"] == [{"slug": "jerusalem", "title": "Jerusalem"}]
        claim = event["claims"][0]
        assert claim["claim_type"] == "historical_consensus"
        assert [s["title"] for s in claim["sources"]] == ["Annals", "Antiquities of the Jews"]
        assert claim["artifacts"][0]["slug"] == "pilate-stone"
        stone = next(a for a in client.get("/api/v1/artifacts").json() if a["slug"] == "pilate-stone")
        assert stone["people"] == [{"slug": "pontius-pilate", "name": "Pontius Pilate", "evidence_role": "states"}]
        assert client.get("/api/v1/people/nobody").status_code == 404
        assert client.get("/api/v1/events/nothing").status_code == 404
    finally:
        app.dependency_overrides.clear()


# ------------------------------------------------------------------ books and the deuterocanon

def test_book_and_deuterocanon_data_point_at_real_rows():
    from scripts import seed_books, seed_deuterocanon as dc
    assert len(seed_books.BOOKS) == 73
    # Chapters in the Douay-Rheims for the books the deuterocanon seed uses.
    last_chapter = {"TOB": 14, "JDT": 16, "EST": 16, "DAN": 14, "SIR": 51, "BAR": 6, "1MA": 16, "2MA": 15}
    sources = {s["slug"] for s in seed_evidence.SOURCES}
    artifacts = {a["slug"]: a for a in ARTIFACTS}
    for slug, p in dc.PEOPLE.items():
        assert all(1 <= c <= last_chapter[b] for b, c in p["chapters"]), slug
        assert all(s in sources for s, *_ in p.get("sources", [])), slug
        for a, role, _ in p.get("artifacts", []):
            assert a in artifacts and artifacts[a]["authenticity"] == "accepted", slug
        if p["attested"] == "yes":  # "named outside the Bible" always shows its evidence
            assert p.get("sources") or p.get("artifacts"), slug
    claim_slugs = [c["slug"] for e in dc.EVENTS.values() for c in e.get("claims", [])]
    claim_slugs += [c["slug"] for cs in seed_evidence.EVENTS.values() for c in cs]
    assert len(claim_slugs) == len(set(claim_slugs))
    for slug, e in dc.EVENTS.items():
        # People added here by slug, or Theographic people by id ("daniel_975").
        assert all(p in dc.PEOPLE or re.fullmatch(r"[a-z]+_[0-9]+", p) for p in e.get("people", [])), slug
        assert all(1 <= c <= last_chapter[b] for b, c in e["chapters"]), slug
        for c in e.get("claims", []):
            assert c.get("sources") or c.get("artifacts"), c["slug"]
    assert all(re.fullmatch(r"[0-9]{5}[a-z]", p["ce"]) for p in dc.PEOPLE.values() if p.get("ce"))


def test_books_and_deuterocanon_load_and_show(conn, tmp_path):
    from scripts import seed_books, seed_deuterocanon as dc
    _load(conn)
    conn.execute(text("""INSERT INTO local_verses (translation_code, book_code, chapter, verse, text)
                         VALUES ('DRC', 'TOB', 1, 1, 'a'), ('DRC', 'TOB', 2, 1, 'b'), ('DRC', 'PSA', 22, 1, 'c')"""))
    assert seed_books.seed(conn) == {"books": 73, "chapters": 3}
    report = dc.seed(conn)
    dc.seed(conn)  # repeatable
    assert report["people"] == len(dc.PEOPLE) and report["claims"] == 7 and report["skipped"] == 0
    app.dependency_overrides[get_conn] = lambda: conn
    try:
        client = TestClient(app)
        books = client.get("/api/v1/books").json()
        assert len(books) == 73 and books[0]["slug"] == "genesis"
        tobit = client.get("/api/v1/books/tobit").json()
        assert tobit["other_names"] == ["Tobias"] and tobit["canon_status"] == "deuterocanonical"
        assert [c["number"] for c in tobit["chapters"]][:2] == [1, 2]
        assert "tobit" in [p["slug"] for p in tobit["people"]]
        assert "tobiass-journey-with-raphael" in [e["slug"] for e in tobit["events"]]
        judas = client.get("/api/v1/people/judas-maccabeus").json()
        assert judas["data_source"] == "curated" and judas["attested_outside_scripture"] == "yes"
        assert judas["passages"][0]["reference"] == "1 Maccabees 3"
        hanukkah = client.get("/api/v1/events/rededication-of-the-temple").json()
        assert hanukkah["claims"][0]["sources"][0]["title"] == "Antiquities of the Jews"
        # Events follow the Catholic order of books: Tobit comes before Matthew.
        order = [e["slug"] for e in client.get("/api/v1/events").json()]
        assert order.index("tobiass-journey-with-raphael") < order.index("crucifixion-and-burial")
        assert client.get("/api/v1/books/nothing").status_code == 404
    finally:
        app.dependency_overrides.clear()
    assert export(conn, tmp_path)["books"] == 73
    assert json.loads((tmp_path / "books" / "tobit.json").read_text())["name"] == "Tobit"
