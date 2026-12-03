"""Load the hand-picked ("curated") artifacts. Safe to re-run: artifacts are updated by slug.

    python -m scripts.seed_artifacts

Run it after scripts.seed_places and scripts.import_openbible_places, so the find sites exist. A find
site that isn't loaded yet is left empty; re-run this script once it is.

Descriptions are DRAFTS, written with AI help. They are stored with notes_status='draft', and the
site shows them as "Being checked" until someone checks each one against sources and sets
notes_status='checked'. Photos are not written here: scripts.import_wikidata_artifacts fills each
curated artifact's empty image and museum fields from Wikidata and Wikimedia Commons.

Years are astronomical: 1 BCE = 0, so 715 BCE = -714.
"""

from sqlalchemy import Connection, text

ARTIFACTS = [
    {
        "slug": "pilate-stone", "name": "Pilate Stone", "artifact_type": "inscription", "wikidata_id": "Q1073819",
        "place_slug": "caesarea", "year_discovered": 1961, "earliest_year": 26, "latest_year": 36,
        "date_label": "26–36 CE", "museum": "Israel Museum, Jerusalem", "authenticity": "accepted",
        "description": (
            "A limestone block found in the Roman theater at Caesarea. Its Latin inscription names "
            "Pontius Pilate as prefect of Judea and records a building he dedicated to the emperor Tiberius."
        ),
        "significance": "Pontius Pilate was a real Roman governor of Judea, as the Gospels say.",
        "authenticity_note": None,
    },
    {
        "slug": "caiaphas-ossuary", "name": "Caiaphas ossuary", "artifact_type": "ossuary", "wikidata_id": "Q5017513",
        "place_slug": "jerusalem", "year_discovered": 1990, "earliest_year": 1, "latest_year": 100,
        "date_label": "1st century CE", "museum": "Israel Museum, Jerusalem", "authenticity": "accepted",
        "description": (
            "A decorated limestone bone box found in a family tomb south of Jerusalem's Old City. One "
            "inscription reads \"Joseph son of Caiaphas.\""
        ),
        "significance": (
            "Likely the burial box of the high priest's family. The Gospels name Caiaphas as the high "
            "priest at Jesus' trial."
        ),
        "authenticity_note": (
            "The box is accepted as genuine. Most scholars link it to the high priest Caiaphas; a few "
            "think the name could belong to another family."
        ),
    },
    {
        "slug": "temple-warning-inscription", "name": "Temple Warning inscription", "artifact_type": "inscription",
        "wikidata_id": "Q16934222", "place_slug": "jerusalem", "year_discovered": 1871,
        "earliest_year": -22, "latest_year": 70, "date_label": "about 23 BCE – 70 CE",
        "museum": "Istanbul Archaeology Museums", "authenticity": "accepted",
        "description": (
            "A stone slab with a Greek warning that non-Jews must not pass the barrier around the Temple's "
            "inner courts, on pain of death."
        ),
        "significance": (
            "The Temple barrier that the historian Josephus describes was real. It helps explain the riot "
            "in Acts 21, when Paul was accused of bringing a Greek into the Temple."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "magdala-stone", "name": "Magdala Stone", "artifact_type": "object", "wikidata_id": "Q22936482",
        "place_slug": "magdala", "year_discovered": 2009, "earliest_year": 1, "latest_year": 70,
        "date_label": "before 70 CE", "museum": None, "authenticity": "accepted",
        "description": (
            "A carved stone block found inside a synagogue at Magdala, on the Sea of Galilee. It shows a "
            "seven-branched menorah."
        ),
        "significance": (
            "Galilean towns had synagogues in Jesus' time, as the Gospels describe when he taught in "
            "them (Mark 1:39)."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "capernaum-synagogue", "name": "Capernaum synagogue", "artifact_type": "building",
        "wikidata_id": "Q2916829", "place_slug": "capernaum", "year_discovered": None,
        "earliest_year": 301, "latest_year": 500, "date_label": "4th–5th century CE",
        "museum": None, "authenticity": "accepted",
        "description": (
            "The ruins of a white limestone synagogue at Capernaum. It was built centuries after Jesus, on "
            "top of older black basalt walls."
        ),
        "significance": (
            "Capernaum was a real Jewish town on the Sea of Galilee. Some excavators date the basalt walls "
            "under the synagogue to the 1st century, the time of the synagogue in Mark 1:21."
        ),
        "authenticity_note": (
            "The building is genuine. Whether the basalt walls beneath it belong to the synagogue Jesus "
            "knew is debated."
        ),
    },
    {
        "slug": "siloam-inscription", "name": "Siloam inscription", "artifact_type": "inscription",
        "wikidata_id": "Q744869", "place_slug": "siloam", "year_discovered": 1880,
        "earliest_year": -714, "latest_year": -685, "date_label": "about 700 BCE",
        "museum": "Istanbul Archaeology Museums", "authenticity": "accepted",
        "description": (
            "A Hebrew inscription carved inside the water tunnel under Jerusalem's City of David. It tells "
            "how two teams of diggers, cutting from opposite ends, met in the middle."
        ),
        "significance": (
            "The tunnel that 2 Kings 20:20 and 2 Chronicles 32:30 credit to King Hezekiah is real and can "
            "still be walked through today."
        ),
        "authenticity_note": "Most scholars date it to Hezekiah's reign; a few argue for a later date.",
    },
    {
        "slug": "james-ossuary", "name": "James ossuary", "artifact_type": "ossuary", "wikidata_id": "Q304427",
        "place_slug": None, "year_discovered": 2002, "earliest_year": 1, "latest_year": 100,
        "date_label": "1st century CE", "museum": None, "authenticity": "debated",
        "description": (
            "A limestone bone box inscribed \"James, son of Joseph, brother of Jesus.\" It came from a "
            "private collector, so where it was found is unknown."
        ),
        "significance": (
            "Not evidence. If the whole inscription is genuine, it would be the earliest mention of Jesus "
            "on an object, but that is disputed."
        ),
        "authenticity_note": (
            "The box itself is ancient. Experts disagree on whether the words \"brother of Jesus\" are "
            "original. In 2012 an Israeli court cleared its owner of forgery, but said that did not prove "
            "the inscription genuine."
        ),
    },
    # ---- Finds that name people and events in the Bible, used as evidence by scripts/seed_evidence.py.
    # Several were found far from the Holy Land (Nineveh, Babylon, Delphi). Where the find spot is a
    # place in the Bible it is set here; otherwise the Wikidata import fills it in.
    {
        "slug": "tel-dan-stele", "name": "Tel Dan Stele", "artifact_type": "inscription", "wikidata_id": "Q516354",
        "place_slug": "dan", "year_discovered": 1993, "earliest_year": -899, "latest_year": -800,
        "date_label": "9th century BCE", "museum": "Israel Museum, Jerusalem", "authenticity": "accepted",
        "description": (
            "Pieces of a basalt victory monument set up by an Aramean king, found at Tel Dan in northern "
            "Israel in 1993 and 1994. Its Aramaic inscription boasts of defeating the king of Israel and "
            "a king of the \"House of David.\""
        ),
        "significance": (
            "Most scholars read it as the earliest mention of David outside the Bible: the royal family of "
            "Judah was known by his name about 150 years after his time."
        ),
        "authenticity_note": (
            "The stone is accepted as genuine. Most scholars read the words \"bytdwd\" as \"House of "
            "David\"; a few have proposed other readings."
        ),
    },
    {
        "slug": "mesha-stele", "name": "Mesha Stele", "artifact_type": "inscription", "wikidata_id": "Q724954",
        "place_slug": None, "year_discovered": 1868, "earliest_year": -849, "latest_year": -829,
        "date_label": "about 840 BCE", "museum": "Louvre, Paris", "authenticity": "accepted",
        "description": (
            "A black basalt stone set up by King Mesha of Moab, found at Dhiban in Jordan in 1868. Its "
            "inscription tells how Mesha freed Moab from Israel, which had ruled it under Omri and his son."
        ),
        "significance": (
            "Omri was a real king of Israel, and Moab did rebel against Israel, as 2 Kings 3 describes, "
            "though the two accounts tell the story from opposite sides."
        ),
        "authenticity_note": (
            "Genuine. The stone was broken soon after it was found and was pieced back together, partly "
            "from a paper impression made before it broke."
        ),
    },
    {
        "slug": "kurkh-monolith", "name": "Kurkh Monolith of Shalmaneser III", "artifact_type": "inscription",
        "wikidata_id": "Q1793123", "place_slug": None, "year_discovered": 1861, "earliest_year": -852,
        "latest_year": -851, "date_label": "about 852 BCE", "museum": "British Museum, London",
        "authenticity": "accepted",
        "description": (
            "A stone monument of the Assyrian king Shalmaneser III, found at Kurkh in southeastern Turkey "
            "in 1861. It describes his battle against an alliance of kings at Qarqar in 853 BCE."
        ),
        "significance": (
            "It names \"Ahab the Israelite\" among his enemies, with 2,000 chariots and 10,000 soldiers. "
            "It is one of the earliest mentions of a king of Israel outside the Bible."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "black-obelisk", "name": "Black Obelisk of Shalmaneser III", "artifact_type": "inscription",
        "wikidata_id": "Q1471650", "place_slug": "calah", "year_discovered": 1846, "earliest_year": -826,
        "latest_year": -826, "date_label": "about 827 BCE", "museum": "British Museum, London",
        "authenticity": "accepted",
        "description": (
            "A black limestone pillar of the Assyrian king Shalmaneser III, found at Nimrud (biblical "
            "Calah) in Iraq in 1846. Its carved panels show rulers bringing him tribute."
        ),
        "significance": (
            "One panel names \"Jehu son of Omri\" and shows a man bowing before the king, perhaps Jehu "
            "or his envoy. It may be the only surviving picture of a king of Israel or his envoy."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "sennacherib-prism", "name": "Sennacherib's Annals (Taylor Prism)", "artifact_type": "inscription",
        "wikidata_id": None, "place_slug": "nineveh", "year_discovered": 1830, "earliest_year": -690,
        "latest_year": -690, "date_label": "about 691 BCE", "museum": "British Museum, London",
        "authenticity": "accepted",
        "description": (
            "A six-sided clay prism recording the campaigns of the Assyrian king Sennacherib, found at "
            "Nineveh in 1830. Other copies of the same text are in Chicago and Jerusalem."
        ),
        "significance": (
            "It describes his attack on Judah in 701 BCE: he says he took 46 of Hezekiah's walled towns "
            "and shut Hezekiah up in Jerusalem \"like a bird in a cage.\" Like 2 Kings 18–19, it doesn't "
            "say he took Jerusalem."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "lachish-reliefs", "name": "Lachish reliefs", "artifact_type": "object", "wikidata_id": "Q17007389",
        "place_slug": "nineveh", "year_discovered": None, "earliest_year": -699, "latest_year": -680,
        "date_label": "about 700–681 BCE", "museum": "British Museum, London", "authenticity": "accepted",
        "description": (
            "Carved stone panels from Sennacherib's palace at Nineveh showing his army besieging and "
            "capturing Lachish, the second city of Judah, in 701 BCE."
        ),
        "significance": (
            "The siege of Lachish that 2 Kings 18:14 and 2 Chronicles 32:9 mention was real. The panels "
            "show the attack, the captives, and the plunder."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "hezekiah-seal-impression", "name": "Hezekiah's seal impression", "artifact_type": "inscription",
        "wikidata_id": None, "place_slug": "ophel", "year_discovered": 2009, "earliest_year": -726,
        "latest_year": -697, "date_label": "about 727–698 BCE", "museum": None, "authenticity": "accepted",
        "description": (
            "A small clay seal impression, about a centimeter across, found in 2009 in excavations at the "
            "Ophel, beside the Temple Mount in Jerusalem. It was announced in 2015."
        ),
        "significance": (
            "Its Hebrew inscription reads \"Belonging to Hezekiah [son of] Ahaz, king of Judah,\" the king "
            "of 2 Kings 18–20."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "babylonian-chronicle", "name": "Babylonian Chronicle of Nebuchadnezzar's early years",
        "artifact_type": "inscription", "wikidata_id": None, "place_slug": None, "year_discovered": None,
        "earliest_year": None, "latest_year": None, "date_label": "covers 605–594 BCE",
        "museum": "British Museum, London", "authenticity": "accepted",
        "description": (
            "A clay tablet, one of the Babylonian Chronicles, which record the main events of each "
            "king's reign year by year. This one covers the first eleven years of Nebuchadnezzar II."
        ),
        "significance": (
            "It records that in his seventh year (597 BCE) Nebuchadnezzar besieged \"the city of Judah,\" "
            "captured it, seized its king, and appointed a king of his own choice, as 2 Kings 24:10–17 tells."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "jehoiachin-ration-tablets", "name": "Jehoiachin's ration tablets", "artifact_type": "inscription",
        "wikidata_id": "Q16851192", "place_slug": None, "year_discovered": None, "earliest_year": -594,
        "latest_year": -569, "date_label": "about 595–570 BCE", "museum": "Vorderasiatisches Museum, Berlin",
        "authenticity": "accepted",
        "description": (
            "Clay tablets from a royal storehouse in Babylon, listing oil and food given to captives and "
            "foreigners at Nebuchadnezzar's court."
        ),
        "significance": (
            "They list rations for \"Jehoiachin, king of Judah\" and his sons, a captive king living in "
            "Babylon as 2 Kings 24–25 describes."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "cyrus-cylinder", "name": "Cyrus Cylinder", "artifact_type": "inscription", "wikidata_id": "Q405008",
        "place_slug": None, "year_discovered": 1879, "earliest_year": -538, "latest_year": -537,
        "date_label": "about 539–538 BCE", "museum": "British Museum, London", "authenticity": "accepted",
        "description": (
            "A clay cylinder written in Babylonian cuneiform after Cyrus the Great of Persia took Babylon "
            "in 539 BCE, found at Babylon in 1879."
        ),
        "significance": (
            "Cyrus says he let peoples who had been carried off to Babylon go home and rebuild their "
            "shrines. It doesn't mention the Jews, but it matches the policy behind the decree in Ezra 1."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "gallio-inscription", "name": "Gallio Inscription (Delphi)", "artifact_type": "inscription",
        "wikidata_id": "Q5254406", "place_slug": None, "year_discovered": None, "earliest_year": 51,
        "latest_year": 52, "date_label": "about 52 CE", "museum": "Delphi Archaeological Museum",
        "authenticity": "accepted",
        "description": (
            "Pieces of a letter from the emperor Claudius carved in stone at Delphi, Greece. It names "
            "Gallio as proconsul of Achaia, the Roman province that included Corinth."
        ),
        "significance": (
            "Gallio judged Paul's case in Corinth (Acts 18:12–17). Because the letter can be dated to about "
            "52 CE, it is a fixed point for dating Paul's travels."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "heliodorus-stele", "name": "Heliodorus Stele", "artifact_type": "inscription",
        "wikidata_id": "Q12408567", "place_slug": "mareshah", "year_discovered": None, "earliest_year": -177,
        "latest_year": -177, "date_label": "about 178 BCE", "museum": "Israel Museum, Jerusalem",
        "authenticity": "accepted",
        "description": (
            "A limestone stele carved with a royal letter from the Seleucid king Seleucus IV to his chief "
            "minister Heliodorus, about putting a new official in charge of the temples of the region. "
            "Its pieces come from Maresha (biblical Mareshah) in Israel."
        ),
        "significance": (
            "Heliodorus was a real minister of Seleucus IV, the official who, in 2 Maccabees 3, is sent to "
            "seize the Temple treasury in Jerusalem."
        ),
        "authenticity_note": (
            "Genuine. Its lower part first appeared on the antiquities market; matching pieces found in "
            "excavations at Maresha confirmed where it came from."
        ),
    },
    # ---- The faith's later spread (context "spread"): shown only on the map's "today" side, and
    # never evidence for a biblical claim. Find spots are their own coordinates, not a Bible place.
    {
        "slug": "nestorian-stele", "name": "Nestorian Stele", "artifact_type": "inscription",
        "wikidata_id": "Q1554020", "context": "spread",
        "place_slug": None, "year_discovered": None, "earliest_year": 781, "latest_year": 781,
        "date_label": "781 CE", "museum": "Beilin Museum (Forest of Stone Steles), Xi'an", "authenticity": "accepted",
        "find_latitude": 34.16, "find_longitude": 108.56,
        "description": (
            "A stone tablet set up in 781 in Chang'an (today's Xi'an) by Christians of the Church of the "
            "East. Its inscription, in Chinese with some Syriac, tells how Christian teaching reached "
            "China in 635 with a monk named Alopen."
        ),
        "significance": (
            "Christianity had reached China by the 600s, carried along the Silk Road. It shows how far "
            "the faith spread after Bible times, not evidence for events in the Bible."
        ),
        "authenticity_note": None,
    },
    {
        "slug": "st-thomas-mount-cross", "name": "St. Thomas Mount cross", "artifact_type": "inscription",
        "wikidata_id": None, "context": "spread",
        "place_slug": None, "year_discovered": 1547, "earliest_year": 601, "latest_year": 800,
        "date_label": "about 7th–8th century CE", "museum": "St. Thomas Church on the Mount, Chennai",
        "authenticity": "accepted",
        "find_latitude": 13.00513, "find_longitude": 80.19356,
        "description": (
            "A carved stone cross with an inscription in Pahlavi (Middle Persian), found in 1547 at St. "
            "Thomas Mount near Chennai, India, and set into the wall of the church there. Crosses like it "
            "are a symbol of India's Saint Thomas Christians."
        ),
        "significance": (
            "Christians in southern India kept ties to the Church of the East in Persia. It shows how far "
            "the faith spread after Bible times, not evidence that the Apostle Thomas preached in India, "
            "which rests on tradition."
        ),
        "authenticity_note": "The cross is ancient, but scholars date it differently, from about the 6th to the 9th century.",
    },
]


def seed(conn: Connection) -> int:
    places = dict(conn.execute(text("SELECT slug, id FROM places")).all())
    for a in ARTIFACTS:
        row = {"context": "biblical", "find_latitude": None, "find_longitude": None,
               **{k: v for k, v in a.items() if k != "place_slug"}}
        row["place_id"] = places.get(a["place_slug"])
        row["source_url"] = f"https://www.wikidata.org/wiki/{a['wikidata_id']}" if a["wikidata_id"] else None
        # A Wikidata import of the same item is replaced by the curated row.
        conn.execute(text("DELETE FROM artifacts WHERE data_source = 'wikidata' AND wikidata_id = :wikidata_id"), row)
        conn.execute(text("""
            INSERT INTO artifacts (slug, name, artifact_type, description, significance, notes_status,
                                   authenticity, authenticity_note, year_discovered, found_at_place_id,
                                   earliest_year, latest_year, date_label, museum, data_source,
                                   source_url, wikidata_id, context, find_latitude, find_longitude)
            VALUES (:slug, :name, :artifact_type, :description, :significance, 'draft',
                    :authenticity, :authenticity_note, :year_discovered, :place_id,
                    :earliest_year, :latest_year, :date_label, :museum, 'curated',
                    :source_url, :wikidata_id, :context, :find_latitude, :find_longitude)
            ON CONFLICT (slug) DO UPDATE SET
                name = EXCLUDED.name, artifact_type = EXCLUDED.artifact_type,
                description = EXCLUDED.description, significance = EXCLUDED.significance,
                authenticity = EXCLUDED.authenticity, authenticity_note = EXCLUDED.authenticity_note,
                year_discovered = EXCLUDED.year_discovered,
                found_at_place_id = coalesce(EXCLUDED.found_at_place_id, artifacts.found_at_place_id),
                earliest_year = EXCLUDED.earliest_year, latest_year = EXCLUDED.latest_year,
                date_label = EXCLUDED.date_label, museum = coalesce(EXCLUDED.museum, artifacts.museum),
                data_source = 'curated', source_url = EXCLUDED.source_url, wikidata_id = EXCLUDED.wikidata_id,
                context = EXCLUDED.context,
                find_latitude = coalesce(EXCLUDED.find_latitude, artifacts.find_latitude),
                find_longitude = CASE WHEN EXCLUDED.find_latitude IS NULL THEN artifacts.find_longitude
                                      ELSE EXCLUDED.find_longitude END
        """), row)
    return len(ARTIFACTS)


def main() -> None:
    from app.core.database import engine

    with engine.begin() as conn:
        print(f"Seeded {seed(conn)} artifacts.")


if __name__ == "__main__":
    main()
