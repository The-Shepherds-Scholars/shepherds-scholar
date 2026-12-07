"""People and events from the deuterocanonical books, which Theographic doesn't cover. Safe to re-run.

    python -m scripts.seed_deuterocanon

Theographic lists the 66 books of the Protestant Bible, so Tobit, Judith, 1 and 2 Maccabees,
Wisdom, Sirach, Baruch, and the Greek parts of Esther and Daniel have no people or events from it.
This adds the main ones by hand (data_source='curated'), with the evidence from outside the Bible
where there is some: Josephus and Polybius for the Maccabean period, and the Heliodorus Stele.

People Theographic already has (Daniel, Jeremiah, Baruch, Mordecai...) get their chapters in these
books from scripts/catholic_reference.py instead, during the import. Events here can name them by
Theographic id (with an underscore, like "daniel_975"), which stays the same if their slug changes.
Wisdom names no one: it speaks in the voice of a king who asked God for wisdom (Wisdom 9), so
Solomon gets that chapter.

Run after scripts.seed_books (which stores the chapter passages), scripts.seed_artifacts, and
scripts.seed_evidence (which loads the ancient writers).

Verses are given as whole chapters on purpose: the Douay-Rheims follows the Latin Vulgate, whose
verse numbers in Tobit and Judith differ from modern Bibles, but its chapters line up.
Descriptions and statements are DRAFTS written with AI help, shown as "Being checked".
"""

from sqlalchemy import Connection, text

# slug: name, other names, Wikidata id, attested outside Scripture, description, chapters,
# artifacts (slug, role, note), sources (slug, role, locator, note), and ce: the person's article in
# the Catholic Encyclopedia (1913), from Wikidata's P3241, where there is one.
PEOPLE = {
    "tobit": dict(
        name="Tobit", other=["Tobias the Elder", "Tobi"], wikidata="Q12060123", attested="unassessed",
        description="A devout Israelite exiled in Nineveh who buries the dead at great risk, goes blind, and is healed through his son's journey.",
        chapters=[("TOB", 1), ("TOB", 2), ("TOB", 3), ("TOB", 13), ("TOB", 14)]),
    "tobias-son-of-tobit": dict(
        name="Tobias", other=["Tobiah"], wikidata=None, attested="unassessed",
        description="Tobit's son, who travels to Media with the angel Raphael, marries Sarah, and brings home the cure for his father's blindness.",
        chapters=[("TOB", c) for c in range(4, 13)]),
    "sarah-daughter-of-raguel": dict(
        name="Sarah (daughter of Raguel)", other=["Sara"], wikidata=None, attested="unassessed",
        description="Daughter of Raguel, tormented by the demon Asmodeus until she marries Tobias.",
        chapters=[("TOB", 3), ("TOB", 6), ("TOB", 7), ("TOB", 8)]),
    "raphael-the-archangel": dict(
        name="Raphael", other=["Saint Raphael", "Raphael the Archangel"], wikidata="Q56951", attested="unassessed", ce="12640b",
        description="The archangel who travels with Tobias in disguise and then reveals himself as one of the seven who stand before the Lord.",
        chapters=[("TOB", 3), ("TOB", 5), ("TOB", 12)]),
    "raguel-father-of-sarah": dict(
        name="Raguel (father of Sarah)", other=[], wikidata=None, attested="unassessed",
        description="Sarah's father, a kinsman of Tobit living in Media.", chapters=[("TOB", 7), ("TOB", 8)]),
    "anna-wife-of-tobit": dict(
        name="Anna (wife of Tobit)", other=["Anna"], wikidata=None, attested="unassessed",
        description="Tobit's wife, who supports the family while he is blind and waits for her son's return.",
        chapters=[("TOB", 1), ("TOB", 2), ("TOB", 10), ("TOB", 11)]),
    "asmodeus": dict(
        name="Asmodeus", other=[], wikidata=None, attested="unassessed", ce="01792c",
        description="The demon who kills Sarah's seven husbands, driven away when Tobias and Sarah pray.",
        chapters=[("TOB", 3), ("TOB", 8)]),
    "judith-of-bethulia": dict(
        name="Judith (of Bethulia)", other=["Judith"], wikidata=None, attested="unassessed",
        description="A devout widow of Bethulia who goes into the enemy camp and kills the general Holofernes, saving her people.",
        chapters=[("JDT", c) for c in range(8, 17)]),
    "holofernes": dict(
        name="Holofernes", other=[], wikidata="Q625748", attested="unassessed",
        description="The commander of Nebuchadnezzar's army in the Book of Judith, who besieges Bethulia.",
        chapters=[("JDT", 2), ("JDT", 6), ("JDT", 10), ("JDT", 12), ("JDT", 13)]),
    "achior": dict(
        name="Achior", other=[], wikidata="Q1933173", attested="unassessed",
        description="An Ammonite leader who warns Holofernes about Israel's God and later joins Israel.",
        chapters=[("JDT", 5), ("JDT", 6), ("JDT", 14)]),
    "susanna-of-babylon": dict(
        name="Susanna (wife of Joakim)", other=["Susanna"], wikidata=None, attested="unassessed",
        description="A faithful wife falsely accused by two elders and saved when young Daniel questions them separately (Daniel 13).",
        chapters=[("DAN", 13)]),
    "jesus-son-of-sirach": dict(
        name="Jesus son of Sirach", other=["Ben Sira", "Sirach"], wikidata="Q3092598", attested="unassessed",
        description="A Jerusalem teacher of wisdom around 180 BCE who wrote the Book of Sirach; his grandson translated it into Greek.",
        chapters=[("SIR", 50), ("SIR", 51)]),
    "alexander-the-great": dict(
        name="Alexander the Great", other=["Alexander of Macedon"], wikidata="Q8409", attested="unassessed",
        description="King of Macedon who conquered the Persian Empire; 1 Maccabees opens with his conquests and the division of his empire.",
        chapters=[("1MA", 1), ("1MA", 6)]),
    "antiochus-iv-epiphanes": dict(
        name="Antiochus IV Epiphanes", other=["Antiochus Epiphanes", "Antiochus IV"], wikidata="Q3356", attested="yes",
        description="King of the Seleucid Empire from 175 to 164 BCE, whose ban on Jewish worship set off the Maccabean revolt.",
        chapters=[("1MA", 1), ("1MA", 6), ("2MA", 4), ("2MA", 5), ("2MA", 6), ("2MA", 9)],
        sources=[("polybius-histories", "states", "26.1 and 31.9",
                  "Polybius, who knew his court, describes his odd behavior and his death in Persia after a failed attempt to plunder a temple."),
                 ("josephus-antiquities", "states", "Book 12, chapter 5",
                  "Describes his attack on Jerusalem and the Temple, as 1 Maccabees does.")]),
    "mattathias": dict(
        name="Mattathias", other=["Mathathias"], wikidata="Q75048", attested="yes",
        description="A priest of Modein who refused to offer pagan sacrifice and began the revolt against Antiochus IV with his five sons.",
        chapters=[("1MA", 2)],
        sources=[("josephus-antiquities", "states", "12.6.1–4", "Tells how he began the revolt and, dying, handed the leadership to his sons.")]),
    "judas-maccabeus": dict(
        name="Judas Maccabeus", other=["Judah Maccabee", "Judas Machabeus"], wikidata="Q111559", attested="yes", ce="08541a",
        description="Third son of Mattathias and leader of the revolt, who retook Jerusalem and rededicated the Temple in 164 BCE.",
        chapters=[("1MA", c) for c in range(3, 10)] + [("2MA", 8), ("2MA", 10), ("2MA", 15)],
        sources=[("josephus-antiquities", "states", "Book 12, chapters 6–11",
                  "Tells his campaigns, the rededication of the Temple, and his death in battle.")]),
    "eleazar-avaran": dict(
        name="Eleazar Avaran", other=["Eleazar (son of Mattathias)"], wikidata="Q578133", attested="unassessed",
        description="A brother of Judas Maccabeus, killed in battle when he stabbed a war elephant he thought carried the king.",
        chapters=[("1MA", 2), ("1MA", 6)]),
    "jonathan-apphus": dict(
        name="Jonathan Apphus", other=["Jonathan Maccabeus"], wikidata="Q75043", attested="yes",
        description="Brother of Judas, who led the Jews after him and became high priest.",
        chapters=[("1MA", c) for c in range(9, 13)],
        sources=[("josephus-antiquities", "states", "Book 13, chapters 1–6", "Tells his leadership, his time as high priest, and his capture and death.")]),
    "simon-thassi": dict(
        name="Simon Thassi", other=["Simon Maccabeus"], wikidata="Q359711", attested="yes",
        description="The last surviving son of Mattathias, who made Judea independent and became its high priest and ruler.",
        chapters=[("1MA", c) for c in range(13, 17)],
        sources=[("josephus-antiquities", "states", "Book 13, chapters 6–7", "Tells his rule as high priest and his murder.")]),
    "john-hyrcanus": dict(
        name="John Hyrcanus", other=["John (son of Simon)"], wikidata="Q319043", attested="yes",
        description="Son of Simon, who became high priest and ruler after his father was murdered.",
        chapters=[("1MA", 13), ("1MA", 16)],
        sources=[("josephus-antiquities", "states", "Book 13, chapters 7–10", "Tells his long rule as high priest.")]),
    "eleazar-the-scribe": dict(
        name="Eleazar (the scribe)", other=["Eleazar"], wikidata=None, attested="unassessed",
        description="An elderly scribe who chose death rather than eat pork, or even pretend to, under Antiochus IV.",
        chapters=[("2MA", 6)]),
    "mother-of-the-seven-brothers": dict(
        name="The mother and her seven sons", other=["Maccabean martyrs", "Holy Maccabees"], wikidata="Q2359988",
        attested="unassessed",
        description="A mother and her seven sons martyred for refusing to break God's law; she encourages them with hope in the resurrection.",
        chapters=[("2MA", 7)]),
    "onias-iii": dict(
        name="Onias III", other=["Onias"], wikidata="Q740779", attested="yes",
        description="High priest in Jerusalem when Heliodorus came for the Temple treasury, later murdered.",
        chapters=[("2MA", 3), ("2MA", 4)],
        sources=[("josephus-antiquities", "states", "Book 12", "Names Onias as high priest in this period.")]),
    "heliodorus": dict(
        name="Heliodorus", other=[], wikidata=None, attested="yes",
        description="Chief minister of the Seleucid king Seleucus IV, sent to seize the Temple treasury in Jerusalem (2 Maccabees 3).",
        chapters=[("2MA", 3)],
        artifacts=[("heliodorus-stele", "states", "A royal letter addressed to him by Seleucus IV, about 178 BCE.")]),
    "nicanor-seleucid-general": dict(
        name="Nicanor (Seleucid general)", other=["Nicanor"], wikidata=None, attested="yes",
        description="A Seleucid general defeated and killed by Judas Maccabeus; the Jews celebrated the victory each year as Nicanor's Day.",
        chapters=[("1MA", 7), ("2MA", 8), ("2MA", 14), ("2MA", 15)],
        sources=[("josephus-antiquities", "states", "Book 12, chapter 10", "Tells his defeat and death at Judas's hands.")]),
    # Added December 2026, each checked against the Douay-Rheims for the chapters that name them.
    "simon-son-of-onias": dict(
        name="Simon son of Onias (high priest)", other=["Simon II"], wikidata=None, attested="unassessed",
        description="High priest in Jerusalem around 200 BCE, praised in Sirach 50 for repairing and fortifying the Temple.",
        chapters=[("SIR", 50)]),
    "jason-high-priest": dict(
        name="Jason (high priest)", other=["Jason"], wikidata=None, attested="unassessed",
        description="Brother of Onias III, who bought the high priesthood from Antiochus IV and brought Greek customs into Jerusalem.",
        chapters=[("2MA", 4), ("2MA", 5)]),
    "menelaus": dict(
        name="Menelaus", other=[], wikidata=None, attested="unassessed",
        description="A high priest who outbid Jason for the office and helped Antiochus IV plunder the Temple; later put to death under Antiochus V.",
        chapters=[("2MA", 4), ("2MA", 5), ("2MA", 13)]),
    "antiochus-v-eupator": dict(
        name="Antiochus V Eupator", other=["Antiochus Eupator", "Antiochus V"], wikidata=None, attested="unassessed",
        description="Son of Antiochus IV, who became king of the Seleucid Empire as a boy in 164 BCE, with Lysias ruling for him.",
        chapters=[("1MA", 6), ("2MA", 10), ("2MA", 13)]),
    "lysias": dict(
        name="Lysias", other=[], wikidata=None, attested="unassessed",
        description="Regent of the Seleucid Empire for the young Antiochus V, who led armies against Judas Maccabeus and later made peace.",
        chapters=[("1MA", 3), ("1MA", 4), ("1MA", 6), ("2MA", 11), ("2MA", 13)]),
    "demetrius-i-soter": dict(
        name="Demetrius I Soter", other=["Demetrius I", "Demetrius"], wikidata=None, attested="unassessed",
        description="Seleucid king from 161 to 150 BCE, who sent Bacchides and Nicanor against Judas Maccabeus.",
        chapters=[("1MA", 7), ("1MA", 10), ("2MA", 14)]),
    "bacchides": dict(
        name="Bacchides", other=[], wikidata=None, attested="unassessed",
        description="A Seleucid general sent by Demetrius I, whose army defeated and killed Judas Maccabeus.",
        chapters=[("1MA", 7), ("1MA", 9)]),
    "alcimus": dict(
        name="Alcimus", other=["Jacimus"], wikidata=None, attested="unassessed", ce="01273c",
        description="A priest made high priest by Demetrius I, who opposed Judas Maccabeus.",
        chapters=[("1MA", 7), ("1MA", 9), ("2MA", 14)]),
    "razis": dict(
        name="Razis", other=["Razias"], wikidata=None, attested="unassessed",
        description="An elder of Jerusalem, called the father of the Jews, who chose death rather than be taken by Nicanor's soldiers.",
        chapters=[("2MA", 14)]),
}

# slug: title, chapters, people (slugs here, or Theographic ids), places (map place slugs), claims
EVENTS = {
    "tobiass-journey-with-raphael": dict(
        title="Tobias's journey with the angel Raphael", chapters=[("TOB", c) for c in range(5, 12)],
        people=["tobias-son-of-tobit", "raphael-the-archangel", "sarah-daughter-of-raguel", "raguel-father-of-sarah", "tobit"],
        places=["ecbatana"]),
    "judith-saves-bethulia": dict(
        title="Judith saves Bethulia", chapters=[("JDT", c) for c in range(8, 14)],
        people=["judith-of-bethulia", "holofernes", "achior"]),
    "mordecais-dream": dict(title="Mordecai's dream", chapters=[("EST", 11)], people=["mordecai_2107"]),
    "prayers-of-mordecai-and-esther": dict(
        title="The prayers of Mordecai and Esther", chapters=[("EST", 13), ("EST", 14)], people=["mordecai_2107", "esther_1343"]),
    "the-praise-of-the-ancestors": dict(
        title="The praise of the ancestors", chapters=[("SIR", c) for c in range(44, 51)],
        people=["enoch_1192", "noah_2210", "abraham_58", "isaac_616", "israel_682", "moses_2108", "aaron_1",
                "phinehas_2349", "joshua_1727", "caleb_537", "samuel_2469", "nathan_2153", "david_994", "solomon_2762",
                "elijah_1131", "elisha_1153", "hezekiah_1512", "isaiah_617", "josiah_1730", "jeremiah_853",
                "ezekiel_1237", "zerubbabel_3054", "joshua_893", "nehemiah_2172", "simon-son-of-onias"]),
    "baruch-reads-his-book-in-babylon": dict(
        title="Baruch reads his book to the exiles in Babylon", chapters=[("BAR", 1)], people=["baruch_410", "jehoiachin_791"]),
    "the-letter-of-jeremiah": dict(title="The letter of Jeremiah to the exiles", chapters=[("BAR", 6)], people=["jeremiah_853"]),
    "prayer-of-azariah-in-the-furnace": dict(
        title="The prayer of Azariah and the song of the three young men", chapters=[("DAN", 3)],
        people=["azariah_545", "shadrach_1398", "meshach_2092"]),
    "susanna-and-the-elders": dict(title="Susanna and the elders", chapters=[("DAN", 13)], people=["susanna-of-babylon", "daniel_975"]),
    "bel-and-the-dragon": dict(title="Bel and the Dragon", chapters=[("DAN", 14)], people=["daniel_975", "habakkuk_1334"]),
    "nehemiah-and-the-hidden-fire": dict(title="Nehemiah and the hidden fire", chapters=[("2MA", 1)], people=["nehemiah_2172"]),
    "jeremiah-hides-the-ark": dict(title="Jeremiah hides the tent, the ark, and the altar", chapters=[("2MA", 2)], people=["jeremiah_853"]),
    "judas-offers-sacrifice-for-the-dead": dict(
        title="Judas Maccabeus offers sacrifice for the dead", chapters=[("2MA", 12)], people=["judas-maccabeus"]),
    "heliodorus-at-the-temple": dict(
        title="Heliodorus tries to seize the Temple treasury", chapters=[("2MA", 3)],
        people=["heliodorus", "onias-iii"], places=["jerusalem"],
        claims=[dict(slug="heliodorus-minister-of-seleucus", claim_type="historical_consensus",
                     statement="Heliodorus was the chief minister of the Seleucid king Seleucus IV.",
                     rationale="A royal letter carved in stone is addressed to him by name.",
                     artifacts=[("heliodorus-stele", "states", None)])]),
    "antiochus-desecrates-the-temple": dict(
        title="Antiochus IV desecrates the Temple", chapters=[("1MA", 1), ("2MA", 6)],
        people=["antiochus-iv-epiphanes", "eleazar-the-scribe"], places=["jerusalem"],
        claims=[dict(slug="antiochus-banned-jewish-worship", claim_type="historical_consensus",
                     statement="Around 167 BCE Antiochus IV banned Jewish worship and set up a pagan altar in the Temple in Jerusalem.",
                     rationale="Josephus tells it independently of the books of Maccabees.",
                     sources=[("josephus-antiquities", "states", "12.5.4", None)])]),
    "mattathias-begins-the-revolt": dict(
        title="Mattathias begins the revolt", chapters=[("1MA", 2)],
        people=["mattathias", "judas-maccabeus", "jonathan-apphus", "simon-thassi", "eleazar-avaran"],
        claims=[dict(slug="mattathias-began-revolt", claim_type="historical_consensus",
                     statement="Mattathias, a priest, and his sons began a revolt against Antiochus IV.",
                     rationale="Josephus tells it independently of the books of Maccabees.",
                     sources=[("josephus-antiquities", "states", "12.6.1–2", None)])]),
    "martyrdom-of-the-seven-brothers": dict(
        title="The martyrdom of Eleazar and the seven brothers", chapters=[("2MA", 6), ("2MA", 7)],
        people=["eleazar-the-scribe", "mother-of-the-seven-brothers", "antiochus-iv-epiphanes"]),
    "rededication-of-the-temple": dict(
        title="Judas rededicates the Temple (Hanukkah)", chapters=[("1MA", 4), ("2MA", 10)],
        people=["judas-maccabeus"], places=["jerusalem"],
        claims=[dict(slug="temple-rededicated-164", claim_type="historical_consensus",
                     statement="Judas Maccabeus retook Jerusalem and rededicated the Temple in 164 BCE. Jews remember it each year at Hanukkah.",
                     rationale="Josephus tells it independently of the books of Maccabees.",
                     sources=[("josephus-antiquities", "states", "12.7.6–7",
                               "Josephus says the feast that remembers it was called \"Lights.\"")])]),
    "death-of-antiochus-iv": dict(
        title="Death of Antiochus IV", chapters=[("1MA", 6), ("2MA", 9)],
        people=["antiochus-iv-epiphanes"],
        claims=[dict(slug="antiochus-died-in-persia", claim_type="historical_consensus",
                     statement="Antiochus IV died in Persia in 164 BCE, soon after a failed attempt to plunder a temple there.",
                     rationale="A Greek historian of the time reports it as well.",
                     sources=[("polybius-histories", "states", "31.9",
                               "Polybius says it was a temple in Elymais, where 1 Maccabees 6:1–4 also places it.")])]),
    "judas-defeats-nicanor": dict(
        title="Judas defeats Nicanor", chapters=[("1MA", 7), ("2MA", 15)],
        people=["judas-maccabeus", "nicanor-seleucid-general"],
        claims=[dict(slug="judas-defeated-nicanor", claim_type="historical_consensus",
                     statement="Judas Maccabeus defeated and killed the Seleucid general Nicanor.",
                     rationale="Josephus tells it independently of the books of Maccabees.",
                     sources=[("josephus-antiquities", "states", "Book 12, chapter 10", None)])]),
    "death-of-judas-maccabeus": dict(title="Death of Judas Maccabeus", chapters=[("1MA", 9)], people=["judas-maccabeus", "jonathan-apphus"]),
    "simon-becomes-high-priest": dict(
        title="Simon becomes high priest and ruler", chapters=[("1MA", 13), ("1MA", 14)],
        people=["simon-thassi", "john-hyrcanus"], places=["jerusalem"],
        claims=[dict(slug="simon-ruled-judea", claim_type="historical_consensus",
                     statement="Simon, son of Mattathias, led an independent Judea as its high priest.",
                     rationale="Josephus tells it independently of the books of Maccabees.",
                     sources=[("josephus-antiquities", "states", "Book 13, chapters 6–7", None)])]),
}


def _chapter_ids(conn: Connection, chapters: set[tuple[str, int]]) -> dict[tuple[str, int], object]:
    books = dict(conn.execute(text("SELECT code, name FROM canon_books")).all())
    rows = [{"b": b, "c": c, "label": f"{books[b]} {c}"} for b, c in sorted(chapters)]
    conn.execute(text("""
        INSERT INTO scripture_passages (book_code, chapter_start, versification, canonical_reference)
        VALUES (:b, :c, 'hebrew', :label) ON CONFLICT DO NOTHING
    """), rows)
    return {(r.book_code, r.chapter_start): r.id for r in conn.execute(text("""
        SELECT id, book_code, chapter_start FROM scripture_passages
        WHERE versification = 'hebrew' AND verse_start IS NULL AND chapter_end IS NULL
    """))}


def seed(conn: Connection) -> dict[str, int]:
    chapters = {c for x in [*PEOPLE.values(), *EVENTS.values()] for c in x["chapters"]}
    passage = _chapter_ids(conn, chapters)
    order = dict(conn.execute(text("SELECT code, sort_order FROM canon_books")).all())
    ids = {}
    for t in ("sources", "artifacts", "places"):
        ids[t] = dict(conn.execute(text(f"SELECT slug, id FROM {t} WHERE slug IS NOT NULL")).all())
    missing: list[str] = []

    for slug, p in PEOPLE.items():
        pid = conn.execute(text("""
            INSERT INTO people (slug, name, alternate_names, description, wikidata_id, attested_outside_scripture,
                                catholic_encyclopedia_id, data_source)
            VALUES (:slug, :name, :other, :d, :q, :a, :ce, 'curated')
            ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name, alternate_names = EXCLUDED.alternate_names,
                description = EXCLUDED.description, wikidata_id = EXCLUDED.wikidata_id,
                attested_outside_scripture = EXCLUDED.attested_outside_scripture,
                catholic_encyclopedia_id = EXCLUDED.catholic_encyclopedia_id
            WHERE people.data_source = 'curated'
            RETURNING id
        """), {"slug": slug, "name": p["name"], "other": p["other"], "d": p["description"], "q": p["wikidata"],
               "a": p["attested"], "ce": p.get("ce")}).scalar_one_or_none()
        if pid is None:
            raise RuntimeError(f"Slug {slug} belongs to an imported person; choose another")
        for t in ("person_passages", "person_artifacts", "person_sources"):
            conn.execute(text(f"DELETE FROM {t} WHERE person_id = :p"), {"p": pid})
        conn.execute(text("INSERT INTO person_passages (person_id, passage_id, sort_order) VALUES (:p, :x, :i)"),
                     [{"p": pid, "x": passage[c], "i": i} for i, c in enumerate(p["chapters"])])
        for a, role, note in p.get("artifacts", []):
            if a in ids["artifacts"]:
                conn.execute(text("INSERT INTO person_artifacts (person_id, artifact_id, evidence_role, annotation) VALUES (:p, :a, :r, :n)"),
                             {"p": pid, "a": ids["artifacts"][a], "r": role, "n": note})
            else:
                missing.append(f"artifact {a}")
        for s, role, loc, note in p.get("sources", []):
            if s in ids["sources"]:
                conn.execute(text("""INSERT INTO person_sources (person_id, source_id, evidence_role, locator, annotation)
                                     VALUES (:p, :s, :r, :l, :n)"""), {"p": pid, "s": ids["sources"][s], "r": role, "l": loc, "n": note})
            else:
                missing.append(f"source {s}")
    person_ids = dict(conn.execute(text("SELECT slug, id FROM people WHERE data_source = 'curated'")).all())
    person_ids |= dict(conn.execute(text("SELECT source_ref, id FROM people WHERE data_source = 'theographic'")).all())
    not_loaded: list[str] = []

    claims = 0
    for slug, e in EVENTS.items():
        book, chapter = e["chapters"][0]
        eid = conn.execute(text("""
            INSERT INTO events (slug, title, status, data_source, bible_order)
            VALUES (:slug, :title, 'published', 'curated', :o)
            ON CONFLICT (slug) DO UPDATE SET title = EXCLUDED.title, bible_order = EXCLUDED.bible_order
            WHERE events.data_source = 'curated'
            RETURNING id
        """), {"slug": slug, "title": e["title"], "o": order[book] * 1_000_000 + chapter * 1000}).scalar_one_or_none()
        if eid is None:
            raise RuntimeError(f"Slug {slug} belongs to an imported event; choose another")
        for t in ("event_passages", "event_people", "event_places"):
            conn.execute(text(f"DELETE FROM {t} WHERE event_id = :e"), {"e": eid})
        conn.execute(text("INSERT INTO event_passages (event_id, passage_id, sort_order) VALUES (:e, :x, :i)"),
                     [{"e": eid, "x": passage[c], "i": i} for i, c in enumerate(e["chapters"])])
        for p in e.get("people", []):
            if p in person_ids:
                conn.execute(text("INSERT INTO event_people (event_id, person_id) VALUES (:e, :p)"), {"e": eid, "p": person_ids[p]})
            else:
                not_loaded.append(p)
        for i, pl in enumerate(e.get("places", [])):
            if pl in ids["places"]:
                conn.execute(text("INSERT INTO event_places (event_id, place_id, stop_order) VALUES (:e, :p, :i)"),
                             {"e": eid, "p": ids["places"][pl], "i": i})
            else:
                missing.append(f"place {pl}")
        for i, c in enumerate(e.get("claims", [])):
            cid = conn.execute(text("""
                INSERT INTO claims (slug, event_id, claim_type, statement, rationale, sort_order)
                VALUES (:slug, :e, :t, :s, :r, :i)
                ON CONFLICT (slug) DO UPDATE SET event_id = EXCLUDED.event_id, claim_type = EXCLUDED.claim_type,
                    statement = EXCLUDED.statement, rationale = EXCLUDED.rationale, sort_order = EXCLUDED.sort_order
                RETURNING id
            """), {"slug": c["slug"], "e": eid, "t": c["claim_type"], "s": c["statement"], "r": c["rationale"], "i": i}).scalar_one()
            conn.execute(text("DELETE FROM claim_sources WHERE claim_id = :c"), {"c": cid})
            conn.execute(text("DELETE FROM claim_artifacts WHERE claim_id = :c"), {"c": cid})
            for s, role, loc, note in c.get("sources", []):
                conn.execute(text("""INSERT INTO claim_sources (claim_id, source_id, evidence_role, locator, annotation)
                                     VALUES (:c, :s, :r, :l, :n)"""), {"c": cid, "s": ids["sources"][s], "r": role, "l": loc, "n": note})
            for a, role, note in c.get("artifacts", []):
                conn.execute(text("""INSERT INTO claim_artifacts (claim_id, artifact_id, evidence_role, annotation)
                                     VALUES (:c, :a, :r, :n)"""), {"c": cid, "a": ids["artifacts"][a], "r": role, "n": note})
            claims += 1
    for m in missing:
        print(f"Skipped: {m} isn't loaded yet.")
    for p in sorted(set(not_loaded)):
        print(f"Skipped: person {p} isn't loaded yet (run scripts.import_theographic first).")
    return {"people": len(PEOPLE), "events": len(EVENTS), "claims": claims, "skipped": len(missing),
            "people_not_loaded": len(set(not_loaded))}


def main() -> None:
    from app.core.database import engine

    with engine.begin() as conn:
        print(seed(conn))


if __name__ == "__main__":
    main()
