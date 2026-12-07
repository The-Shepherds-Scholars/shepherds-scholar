"""Load the hand-picked evidence from outside the Bible for people and events. Safe to re-run.

    python -m scripts.seed_evidence

Run it after scripts.seed_artifacts and scripts.import_theographic: it attaches evidence to the
people and events Theographic imported (matched by Theographic id) and to the hand-picked artifacts.
A person, event, or artifact that isn't loaded yet is skipped with a warning; re-run once it is.

What it writes:
  * sources: ancient writers (Josephus, Tacitus, Philo, Augustus), with a link to a public-domain
    English translation. Matched by slug.
  * For each person: a short description (a draft, written with AI help, shown as "Being checked"),
    their Wikidata id (for the artwork import), whether they are attested outside Scripture, and
    the finds and texts that bear on them.
  * For each event: statements (claims) with their label, and the finds and texts behind each one.
    Matched by claim slug.

Evidence roles: states (names them directly), supports, contextualizes (gives background), discusses.
The database only lets an accepted artifact from the world of the Bible state or support something.

Josephus's locators give Whiston's book.chapter.section, which the linked translation uses, with
the modern section numbers in brackets.
"""

import sys

from sqlalchemy import Connection, text

SOURCES = [
    {
        "slug": "tacitus-annals", "source_type": "ancient_text", "title": "Annals", "author": "Tacitus",
        "original_date_label": "about 116 CE", "url": "https://en.wikisource.org/wiki/The_Annals_(Tacitus)",
        "license": "Public domain English translation, on Wikisource",
    },
    {
        "slug": "josephus-antiquities", "source_type": "ancient_text", "title": "Antiquities of the Jews",
        "author": "Flavius Josephus", "original_date_label": "about 93–94 CE",
        "url": "https://www.gutenberg.org/ebooks/2848",
        "license": "Public domain (English translation by William Whiston, 1737)",
    },
    {
        "slug": "josephus-war", "source_type": "ancient_text", "title": "The Jewish War", "author": "Flavius Josephus",
        "original_date_label": "about 75 CE", "url": "https://www.gutenberg.org/ebooks/2850",
        "license": "Public domain (English translation by William Whiston, 1737)",
    },
    {
        "slug": "philo-embassy", "source_type": "ancient_text", "title": "On the Embassy to Gaius",
        "author": "Philo of Alexandria", "original_date_label": "about 41 CE",
        "url": "https://www.earlychristianwritings.com/yonge/book40.html",
        "license": "Public domain (English translation by C. D. Yonge, 1855)",
    },
    {
        "slug": "polybius-histories", "source_type": "ancient_text", "title": "Histories", "author": "Polybius",
        "original_date_label": "about 150–120 BCE",
        "url": "https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Polybius/home.html",
        "license": "Public domain in the US (English translation by W. R. Paton, 1922–1927)",
    },
    {
        "slug": "res-gestae", "source_type": "ancient_text",
        "title": "The Deeds of the Divine Augustus (Res Gestae Divi Augusti)", "author": "Augustus",
        "original_date_label": "14 CE",
        "url": "https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Augustus/Res_Gestae/home.html",
        "license": "Public domain in the US (English translation by F. W. Shipley, 1924)",
    },
]

# Theographic id -> what we know about the person from outside the Bible.
# artifacts: (artifact slug, role, note); sources: (source slug, role, locator, note)
PEOPLE = {
    "pilate_2365": {
        "wikidata_id": "Q17131", "attested": "yes",
        "description": "The Roman prefect (governor) of Judea from about 26 to 36 CE, who sentenced Jesus to death.",
        "artifacts": [("pilate-stone", "states", "Names him as prefect of Judea.")],
        "sources": [
            ("tacitus-annals", "states", "15.44",
             "Says Christ was put to death by the procurator Pontius Pilate in the reign of Tiberius."),
            ("josephus-antiquities", "states", "18.3.1–2 (18.55–62)",
             "Describes Pilate bringing army standards into Jerusalem and paying for an aqueduct with Temple money."),
            ("josephus-war", "states", "2.9.2–4 (2.169–177)", "Tells the same two incidents."),
            ("philo-embassy", "states", "38 (299–305)",
             "Describes Pilate as stubborn and harsh, in a quarrel over shields he set up in Jerusalem."),
        ],
    },
    "caiaphas_532": {
        "wikidata_id": "Q211246", "attested": "yes",
        "description": "High priest in Jerusalem from about 18 to 36 CE, who led the hearing against Jesus.",
        "artifacts": [("caiaphas-ossuary", "supports",
                       "A family bone box inscribed \"Joseph son of Caiaphas.\" Most scholars think it belonged to the high priest's family.")],
        "sources": [("josephus-antiquities", "states", "18.2.2 (18.35) and 18.4.3 (18.95)",
                     "Names \"Joseph, who was called Caiaphas\" as high priest, appointed by the governor Valerius Gratus and later removed by Vitellius.")],
    },
    "jesus_905": {
        "wikidata_id": "Q302", "attested": "yes",
        "description": "Jesus of Nazareth. Besides the New Testament, Roman and Jewish writers of the late first and early second centuries mention him.",
        "artifacts": [],
        "sources": [
            ("tacitus-annals", "states", "15.44",
             "Says \"Christus,\" from whom Christians took their name, was executed by Pontius Pilate in the reign of Tiberius."),
            ("josephus-antiquities", "states", "20.9.1 (20.200); 18.3.3 (18.63–64)",
             "Mentions \"the brother of Jesus, who was called Christ, whose name was James,\" which scholars widely accept as genuine. "
             "A longer passage about Jesus (18.63–64) is debated: most scholars think Josephus wrote a shorter version and later copyists added to it."),
        ],
    },
    "john_1676": {
        "wikidata_id": "Q40662", "attested": "yes",
        "description": "A Jewish preacher who baptized people in the Jordan, Jesus among them, and was put to death by Herod Antipas.",
        "artifacts": [],
        "sources": [("josephus-antiquities", "states", "18.5.2 (18.116–119)",
                     "Calls John \"the Baptist\" and a good man, and says Herod Antipas had him killed at the fortress of Machaerus, fearing he might stir up a revolt. "
                     "The Gospels give a different reason (Mark 6:17–29).")],
    },
    "herod_1504": {
        "wikidata_id": "Q51672", "attested": "yes",
        "description": "Herod the Great, king of Judea under Rome from 37 to 4 BCE, who rebuilt the Temple in Jerusalem.",
        "artifacts": [],
        "sources": [
            ("josephus-antiquities", "states", "Books 14–17", "Tells the story of his life and reign in detail."),
            ("josephus-war", "states", "Book 1", "Tells it again, more briefly."),
        ],
    },
    "herod_1505": {
        "wikidata_id": "Q192950", "attested": "yes",
        "description": "Herod Antipas, son of Herod the Great, ruler of Galilee and Perea from 4 BCE to 39 CE.",
        "artifacts": [],
        "sources": [("josephus-antiquities", "states", "18.5.1–2 and 18.7.1–2",
                     "Describes his marriage to Herodias, his execution of John the Baptist, and his exile by the emperor Caligula.")],
    },
    "herod_1506": {
        "wikidata_id": "Q298636", "attested": "yes",
        "description": "Herod Agrippa I, grandson of Herod the Great and king of Judea from 41 to 44 CE.",
        "artifacts": [],
        "sources": [("josephus-antiquities", "states", "19.8.2 (19.343–352)",
                     "Describes his sudden death at Caesarea after he was hailed as a god, an account close to Acts 12:20–23.")],
    },
    "agrippa_111": {
        "wikidata_id": "Q313419", "attested": "yes",
        "description": "Herod Agrippa II, the last king of Herod's family, before whom Paul spoke at Caesarea (Acts 25–26).",
        "artifacts": [],
        "sources": [("josephus-war", "states", "2.16.4 (2.345–404)",
                     "Records a long speech he gave urging the people of Jerusalem not to rebel against Rome.")],
    },
    "annas_269": {
        "wikidata_id": "Q51680", "attested": "yes",
        "description": "High priest in Jerusalem from 6 to 15 CE and father-in-law of Caiaphas. Five of his sons were high priests after him.",
        "artifacts": [],
        "sources": [("josephus-antiquities", "states", "18.2.1–2 (18.26–35) and 20.9.1 (20.197–198)",
                     "Names Ananus (Annas) son of Seth as high priest and notes that five of his sons held the office.")],
    },
    "felix_1257": {
        "wikidata_id": "Q316915", "attested": "yes",
        "description": "Roman governor of Judea from about 52 to 60 CE, who kept Paul in prison at Caesarea (Acts 23–24).",
        "artifacts": [],
        "sources": [
            ("josephus-antiquities", "states", "20.7.1–2 and 20.8.5–9",
             "Describes his rule of Judea and his marriage to Drusilla, a daughter of Herod Agrippa I, as Acts 24:24 also says."),
            ("tacitus-annals", "states", "12.54", "Mentions Felix as governor of Judea and his harsh rule."),
        ],
    },
    "gallio_1275": {
        "wikidata_id": "Q452194", "attested": "yes",
        "description": "Roman proconsul (governor) of Achaia, in Greece, about 51–52 CE, and brother of the philosopher Seneca.",
        "artifacts": [("gallio-inscription", "states", "Names Gallio as proconsul of Achaia.")],
        "sources": [],
    },
    "augustus_366": {
        "wikidata_id": "Q1405", "attested": "yes",
        "description": "The first Roman emperor (27 BCE–14 CE), whose decree of a census Luke 2:1 places at the time of Jesus' birth.",
        "artifacts": [],
        "sources": [("res-gestae", "states", "Whole text",
                     "His own account of his life and achievements, set up in bronze at his tomb and copied on temples across the empire.")],
    },
    "tiberius_2852": {
        "wikidata_id": "Q1407", "attested": "yes",
        "description": "Roman emperor from 14 to 37 CE. Luke 3:1 dates the start of John the Baptist's preaching to his fifteenth year.",
        "artifacts": [],
        "sources": [("tacitus-annals", "states", "Books 1–6", "Tacitus's Annals cover his reign year by year.")],
    },
    "david_994": {
        "wikidata_id": "Q41370", "attested": "partial",
        "description": "King of Israel, the youngest son of Jesse of Bethlehem, remembered in Scripture as a shepherd, warrior, and singer of psalms.",
        "artifacts": [("tel-dan-stele", "supports",
                       "Mentions a king of the \"House of David,\" the royal family named after him, about 150 years after his time. It doesn't describe David himself.")],
        "sources": [],
    },
    "omri_2243": {
        "wikidata_id": "Q313221", "attested": "yes",
        "description": "King of Israel in the 9th century BCE, who made Samaria his capital (1 Kings 16:23–24).",
        "artifacts": [
            ("mesha-stele", "states", "Says \"Omri was king of Israel\" and oppressed Moab for many days."),
            ("black-obelisk", "discusses", "Calls Jehu \"son of Omri,\" showing that Assyria still named Israel's kings after Omri."),
        ],
        "sources": [],
    },
    "ahab_113": {
        "wikidata_id": "Q235901", "attested": "yes",
        "description": "King of Israel in the 9th century BCE, son of Omri and husband of Jezebel.",
        "artifacts": [("kurkh-monolith", "states",
                       "Names \"Ahab the Israelite\" among the kings who fought Shalmaneser III at Qarqar in 853 BCE.")],
        "sources": [],
    },
    "jehu_817": {
        "wikidata_id": "Q313225", "attested": "yes",
        "description": "King of Israel in the 9th century BCE, who overthrew Ahab's family (2 Kings 9–10).",
        "artifacts": [("black-obelisk", "states",
                       "Names \"Jehu son of Omri\" bringing tribute to Shalmaneser III. The bowing figure may be Jehu or his envoy.")],
        "sources": [],
    },
    "mesha_2009": {
        "wikidata_id": "Q350258", "attested": "yes",
        "description": "King of Moab in the 9th century BCE, who rebelled against Israel (2 Kings 3:4–5).",
        "artifacts": [("mesha-stele", "states", "His own inscription, telling how he freed Moab from Israel.")],
        "sources": [],
    },
    "hezekiah_1512": {
        "wikidata_id": "Q244912", "attested": "yes",
        "description": "King of Judah around 700 BCE, who held out when the Assyrians besieged Jerusalem (2 Kings 18–20).",
        "artifacts": [
            ("hezekiah-seal-impression", "states", "Reads \"Belonging to Hezekiah [son of] Ahaz, king of Judah.\""),
            ("sennacherib-prism", "states",
             "Sennacherib names \"Hezekiah the Judahite\" and says he shut him up in Jerusalem \"like a bird in a cage.\""),
            ("siloam-inscription", "contextualizes",
             "Records the digging of a water tunnel, which 2 Kings 20:20 credits to Hezekiah. The inscription itself doesn't name him."),
        ],
        "sources": [],
    },
    "sennacherib_2489": {
        "wikidata_id": "Q207140", "attested": "yes",
        "description": "King of Assyria from 705 to 681 BCE, who invaded Judah in 701 BCE.",
        "artifacts": [
            ("sennacherib-prism", "states", "His own record of the campaign against Judah."),
            ("lachish-reliefs", "states", "Panels from his palace showing his army capturing Lachish."),
        ],
        "sources": [],
    },
    "nebuchadnezzar_2167": {
        "wikidata_id": "Q12591", "attested": "yes",
        "description": "King of Babylon from 605 to 562 BCE, who captured Jerusalem in 597 BCE and destroyed it about ten years later.",
        "artifacts": [
            ("babylonian-chronicle", "states", "Records his capture of \"the city of Judah\" in 597 BCE."),
            ("jehoiachin-ration-tablets", "contextualizes", "Record rations his storehouse gave the captive king of Judah."),
        ],
        "sources": [],
    },
    "jehoiachin_791": {
        "wikidata_id": "Q319049", "attested": "yes",
        "description": "King of Judah for three months in 597 BCE, taken captive to Babylon by Nebuchadnezzar (2 Kings 24:8–15).",
        "artifacts": [
            ("jehoiachin-ration-tablets", "states", "List rations for \"Jehoiachin, king of Judah\" and his sons."),
            ("babylonian-chronicle", "supports", "Records that Nebuchadnezzar seized the king of Judah in 597 BCE, without naming him."),
        ],
        "sources": [],
    },
    "cyrus_968": {
        "wikidata_id": "Q8423", "attested": "yes",
        "description": "Founder of the Persian Empire, who took Babylon in 539 BCE and let the exiles of Judah return home (Ezra 1).",
        "artifacts": [("cyrus-cylinder", "states",
                       "His own account of taking Babylon. It says he let deported peoples go home, though it doesn't mention the Jews.")],
        "sources": [],
    },
    # Mary, Joseph, and the "brethren of the Lord", described as the Church teaches. Theographic
    # lists James, Jude, Joses, and Simon as Mary and Joseph's sons (see scripts/catholic_reference.py).
    "mary_1938": {
        "wikidata_id": "Q345", "attested": "unassessed",
        "description": "The Virgin Mary, Mother of Jesus and Mother of God. The Church teaches that she was conceived without sin, "
                       "remained a virgin all her life, and was taken body and soul into heaven.",
        "artifacts": [], "sources": [],
    },
    "joseph_1715": {
        "wikidata_id": "Q128267", "attested": "unassessed",
        "description": "Saint Joseph, husband of the Virgin Mary and foster father of Jesus, a descendant of David (Matthew 1:16–25).",
        "artifacts": [], "sources": [],
    },
    "james_719": {
        "wikidata_id": None, "attested": "yes",
        "description": "Leader of the Church in Jerusalem, called \"the brother of the Lord\" (Galatians 1:19). The Church teaches that "
                       "Mary remained a virgin, so the \"brethren of the Lord\" were relatives of Jesus, such as cousins. "
                       "Many identify him with the apostle James son of Alphaeus.",
        "artifacts": [],
        "sources": [("josephus-antiquities", "states", "20.9.1 (20.200)",
                     "Says the high priest Ananus had \"the brother of Jesus, who was called Christ, whose name was James\" stoned, "
                     "about 62 CE. Josephus uses \"brother\" as the Gospels do; the word doesn't settle how they were related.")],
    },
    **{ref: {
        "wikidata_id": None, "attested": "unassessed",
        "description": f"One of the four men the Gospels name as the \"brethren\" of Jesus ({verses}). The Church teaches "
                       "that Mary remained a virgin, so they were relatives of Jesus, not her sons.",
        "artifacts": [], "sources": [],
    } for ref, verses in [("jude_1756", "Matthew 13:55; Mark 6:3"), ("joses_1721", "Matthew 13:55; Mark 6:3"),
                          ("simon_2747", "Matthew 13:55; Mark 6:3")]},
}

# Theographic event id -> statements about it, each with its evidence.
EVENTS = {
    "459": [{
        "slug": "crucified-under-pilate", "claim_type": "historical_consensus",
        "statement": "Jesus was put to death by crucifixion under Pontius Pilate, the Roman governor of Judea.",
        "rationale": "Roman and Jewish writers who were not Christians report it. Historians count it among the best-attested facts about Jesus.",
        "sources": [
            ("tacitus-annals", "states", "15.44", None),
            ("josephus-antiquities", "supports", "18.3.3 (18.63–64)",
             "Says Pilate condemned Jesus to the cross. Most scholars think copyists added to this passage, but that Josephus's original mentioned the crucifixion."),
        ],
        "artifacts": [("pilate-stone", "contextualizes", "Shows Pilate was prefect of Judea at the time. It doesn't mention Jesus.")],
    }],
    "226": [
        {
            "slug": "hezekiah-king-of-judah", "claim_type": "historical_consensus",
            "statement": "Hezekiah son of Ahaz was king of Judah.",
            "rationale": "His own seal impression and the annals of the Assyrian king who fought him both name him.",
            "sources": [],
            "artifacts": [
                ("hezekiah-seal-impression", "states", None),
                ("sennacherib-prism", "states", None),
            ],
        },
        {
            "slug": "sennacherib-invaded-judah", "claim_type": "historical_consensus",
            "statement": "Sennacherib of Assyria invaded Judah in 701 BCE, captured Lachish, and besieged Hezekiah in Jerusalem. Neither the Bible nor his own records say he took the city.",
            "rationale": "The Bible and Assyrian records tell the same campaign from opposite sides.",
            "sources": [],
            "artifacts": [
                ("sennacherib-prism", "states", None),
                ("lachish-reliefs", "supports", "Show the siege and capture of Lachish."),
                ("siloam-inscription", "contextualizes", "Records the tunnel 2 Kings 20:20 credits to Hezekiah, likely dug to protect Jerusalem's water."),
            ],
        },
    ],
    "178": [{
        "slug": "ahab-at-qarqar", "claim_type": "historical_consensus",
        "statement": "Ahab, king of Israel, fought the Assyrian king Shalmaneser III at Qarqar in 853 BCE with a large force of chariots.",
        "rationale": "The Bible doesn't mention this battle; an Assyrian monument does.",
        "sources": [],
        "artifacts": [("kurkh-monolith", "states", None)],
    }],
    "190": [{
        "slug": "jehu-paid-tribute", "claim_type": "historical_consensus",
        "statement": "Jehu, king of Israel, paid tribute to the Assyrian king Shalmaneser III.",
        "rationale": "The Bible doesn't record this; an Assyrian monument does.",
        "sources": [],
        "artifacts": [("black-obelisk", "states", None)],
    }],
    "468": [{
        "slug": "nebuchadnezzar-took-jerusalem-597", "claim_type": "historical_consensus",
        "statement": "Nebuchadnezzar of Babylon captured Jerusalem in 597 BCE, took its king captive, and set up a king of his own choice.",
        "rationale": "A Babylonian chronicle records the same events as 2 Kings 24:10–17.",
        "sources": [],
        "artifacts": [("babylonian-chronicle", "states", None)],
    }],
    "477": [{
        "slug": "jehoiachin-in-babylon", "claim_type": "historical_consensus",
        "statement": "Jehoiachin, the captive king of Judah, lived in Babylon and was given food from the king's storehouse.",
        "rationale": "Babylonian ration lists name him. They date from about 592 BCE, years before the release in 2 Kings 25:27–30.",
        "sources": [],
        "artifacts": [("jehoiachin-ration-tablets", "states", None)],
    }],
    "480": [{
        "slug": "cyrus-let-peoples-return", "claim_type": "historical_consensus",
        "statement": "Cyrus the Great took Babylon in 539 BCE and let peoples who had been deported there return home.",
        "rationale": "The Cyrus Cylinder doesn't name the Jews, but it describes the policy behind the decree in Ezra 1:1–4.",
        "sources": [],
        "artifacts": [("cyrus-cylinder", "states", None)],
    }],
    "360": [{
        "slug": "gallio-proconsul-of-achaia", "claim_type": "historical_consensus",
        "statement": "Gallio was proconsul of Achaia around 51–52 CE, the time Acts 18:12 places Paul in Corinth.",
        "rationale": "An inscription at Delphi names him in that office and can be dated.",
        "sources": [],
        "artifacts": [("gallio-inscription", "states", None)],
    }],
    "276": [{
        "slug": "john-executed-by-antipas", "claim_type": "historical_consensus",
        "statement": "Herod Antipas imprisoned John the Baptist and had him put to death.",
        "rationale": "Josephus reports it independently of the Gospels.",
        "sources": [("josephus-antiquities", "states", "18.5.2 (18.116–119)",
                     "Josephus says it happened at the fortress of Machaerus because Herod feared John's influence; "
                     "the Gospels say it was because John condemned Herod's marriage (Mark 6:17–29).")],
        "artifacts": [],
    }],
}


def seed(conn: Connection) -> dict[str, int]:
    warnings: list[str] = []
    for s in SOURCES:
        conn.execute(text("""
            INSERT INTO sources (slug, source_type, title, author, original_date_label, url, license)
            VALUES (:slug, :source_type, :title, :author, :original_date_label, :url, :license)
            ON CONFLICT (slug) DO UPDATE SET
                source_type = EXCLUDED.source_type, title = EXCLUDED.title, author = EXCLUDED.author,
                original_date_label = EXCLUDED.original_date_label, url = EXCLUDED.url, license = EXCLUDED.license
        """), s)
    source_ids = dict(conn.execute(text("SELECT slug, id FROM sources WHERE slug IS NOT NULL")).all())
    artifact_ids = dict(conn.execute(text("SELECT slug, id FROM artifacts")).all())
    person_ids = dict(conn.execute(text("SELECT source_ref, id FROM people WHERE source_ref IS NOT NULL")).all())
    event_ids = dict(conn.execute(text("SELECT source_ref, id FROM events WHERE source_ref IS NOT NULL")).all())

    def found(kind: str, ids: dict, key: str) -> bool:
        if key not in ids:
            warnings.append(f"{kind} {key} isn't loaded yet")
            return False
        return True

    people = links = 0
    for ref, p in PEOPLE.items():
        if not found("Person", person_ids, ref):
            continue
        pid = person_ids[ref]
        conn.execute(text("""
            UPDATE people SET description = :d, wikidata_id = :q, attested_outside_scripture = :a
            WHERE id = :id
        """), {"d": p["description"], "q": p["wikidata_id"], "a": p["attested"], "id": pid})
        conn.execute(text("DELETE FROM person_artifacts WHERE person_id = :id"), {"id": pid})
        conn.execute(text("DELETE FROM person_sources WHERE person_id = :id"), {"id": pid})
        for slug, role, note in p["artifacts"]:
            if found("Artifact", artifact_ids, slug):
                conn.execute(text("""INSERT INTO person_artifacts (person_id, artifact_id, evidence_role, annotation)
                                     VALUES (:p, :a, :r, :n)"""), {"p": pid, "a": artifact_ids[slug], "r": role, "n": note})
                links += 1
        for slug, role, locator, note in p["sources"]:
            conn.execute(text("""INSERT INTO person_sources (person_id, source_id, evidence_role, locator, annotation)
                                 VALUES (:p, :s, :r, :l, :n)"""),
                         {"p": pid, "s": source_ids[slug], "r": role, "l": locator, "n": note})
            links += 1
        people += 1

    claims = 0
    for ref, statements in EVENTS.items():
        if not found("Event", event_ids, ref):
            continue
        for i, c in enumerate(statements):
            cid = conn.execute(text("""
                INSERT INTO claims (slug, event_id, claim_type, statement, rationale, sort_order)
                VALUES (:slug, :e, :t, :s, :r, :i)
                ON CONFLICT (slug) DO UPDATE SET event_id = EXCLUDED.event_id, claim_type = EXCLUDED.claim_type,
                    statement = EXCLUDED.statement, rationale = EXCLUDED.rationale, sort_order = EXCLUDED.sort_order
                RETURNING id
            """), {"slug": c["slug"], "e": event_ids[ref], "t": c["claim_type"], "s": c["statement"],
                   "r": c["rationale"], "i": i}).scalar_one()
            conn.execute(text("DELETE FROM claim_sources WHERE claim_id = :c"), {"c": cid})
            conn.execute(text("DELETE FROM claim_artifacts WHERE claim_id = :c"), {"c": cid})
            for slug, role, locator, note in c["sources"]:
                conn.execute(text("""INSERT INTO claim_sources (claim_id, source_id, evidence_role, locator, annotation)
                                     VALUES (:c, :s, :r, :l, :n)"""),
                             {"c": cid, "s": source_ids[slug], "r": role, "l": locator, "n": note})
                links += 1
            for slug, role, note in c["artifacts"]:
                if found("Artifact", artifact_ids, slug):
                    conn.execute(text("""INSERT INTO claim_artifacts (claim_id, artifact_id, evidence_role, annotation)
                                         VALUES (:c, :a, :r, :n)"""), {"c": cid, "a": artifact_ids[slug], "r": role, "n": note})
                    links += 1
            claims += 1

    for w in warnings:
        print(f"Skipped: {w}.", file=sys.stderr)
    return {"sources": len(SOURCES), "people": people, "claims": claims, "evidence_links": links, "skipped": len(warnings)}


def main() -> None:
    from app.core.database import engine

    with engine.begin() as conn:
        print(seed(conn))


if __name__ == "__main__":
    main()
