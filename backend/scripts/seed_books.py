"""Fill in each book's other names and description, and store a passage for every chapter. Safe to re-run.

    python -m scripts.seed_books

Run after the Douay-Rheims import (scripts.import_douay_rheims), since the chapters come from its
verses. Descriptions are DRAFTS written with AI help (notes_status='draft'); the site shows them as
"Being checked" until someone checks them.

Other names include the Douay-Rheims names, which follow the Latin Vulgate: 1-2 Samuel are 1-2
Kings, 1-2 Kings are 3-4 Kings, 1-2 Chronicles are 1-2 Paralipomenon, and so on.

Chapter passages are stored with versification 'hebrew' (modern numbering), like the rest of the
site's passages, so Psalm 23 opens the Douay-Rheims's Psalm 22.
"""

from sqlalchemy import Connection, text

# code: (other names, description)
BOOKS: dict[str, tuple[list[str], str]] = {
    "GEN": ([], "The beginning: the creation of the world, the first sin, the flood, and the stories of Abraham, Isaac, Jacob, and Joseph."),
    "EXO": ([], "Israel's escape from slavery in Egypt under Moses, the covenant at Mount Sinai, and the Ten Commandments."),
    "LEV": ([], "Laws for worship, sacrifice, the priesthood, and holiness in daily life."),
    "NUM": ([], "Israel's forty years in the wilderness, from Mount Sinai to the edge of the Promised Land."),
    "DEU": ([], "Moses' farewell speeches, retelling the Law before Israel enters the Promised Land."),
    "JOS": (["Josue"], "Israel enters and settles the land of Canaan under Joshua."),
    "JDG": ([], "The leaders who rescued Israel before it had kings, such as Deborah, Gideon, and Samson."),
    "RUT": ([], "A Moabite widow's loyalty to her mother-in-law; she becomes the great-grandmother of King David."),
    "1SA": (["1 Kings", "1 Kingdoms"], "The prophet Samuel, Saul as Israel's first king, and the rise of young David."),
    "2SA": (["2 Kings", "2 Kingdoms"], "David's reign as king of Israel, its triumphs and its troubles."),
    "1KI": (["3 Kings", "3 Kingdoms"], "Solomon and the Temple, the split into two kingdoms, and the prophet Elijah."),
    "2KI": (["4 Kings", "4 Kingdoms"], "The kings of Israel and Judah until Assyria and Babylon conquer them."),
    "1CH": (["1 Paralipomenon"], "Israel's history retold from Adam to David, centered on worship and the Temple."),
    "2CH": (["2 Paralipomenon"], "The kings of Judah from Solomon to the exile in Babylon, and Cyrus's decree to return."),
    "EZR": (["1 Esdras"], "The return from exile and the rebuilding of the Temple in Jerusalem."),
    "NEH": (["2 Esdras"], "Nehemiah rebuilds Jerusalem's walls, and the people renew their covenant with God."),
    "TOB": (["Tobias"], "A faithful family in exile: blind Tobit, his son Tobias, and the angel Raphael who guides him."),
    "JDT": ([], "The widow Judith saves her town from the Assyrian general Holofernes."),
    "EST": ([], "Queen Esther saves the Jews of Persia from destruction. Catholic Bibles include its Greek additions."),
    "1MA": (["1 Machabees"], "The Jewish revolt against the Seleucid king Antiochus IV, led by Mattathias and his sons."),
    "2MA": (["2 Machabees"], "The Maccabean revolt retold, with the martyrs who died for the Law and prayer for the dead."),
    "JOB": ([], "A righteous man loses everything and asks why; God answers from the whirlwind."),
    "PSA": (["Psalter"], "One hundred fifty prayers and songs, Israel's prayer book and the Church's."),
    "PRO": ([], "Short sayings of wisdom for daily life, many credited to Solomon."),
    "ECC": (["Qoheleth"], "A teacher reflects on the meaning of life: \"Vanity of vanities, all is vanity.\""),
    "SNG": (["Song of Solomon", "Canticle of Canticles", "Canticles"], "Love poems between a bride and groom, read by Jews and Christians as the love between God and his people."),
    "WIS": (["Wisdom of Solomon"], "A reflection on God's wisdom, justice, and the hope of immortality, written in Greek."),
    "SIR": (["Ecclesiasticus", "Ben Sira"], "The teaching of Jesus son of Sirach, a Jerusalem sage, on wisdom and everyday faithfulness."),
    "ISA": (["Isaias"], "The prophet Isaiah: judgment and comfort, and promises of the Messiah and the suffering servant."),
    "JER": (["Jeremias"], "The prophet Jeremiah warns Judah before the fall of Jerusalem and promises a new covenant."),
    "LAM": ([], "Five poems of mourning over the destruction of Jerusalem."),
    "BAR": (["Baruch and the Letter of Jeremiah"], "Words of Baruch, Jeremiah's scribe, to the exiles in Babylon; its last chapter is the Letter of Jeremiah."),
    "EZK": (["Ezechiel"], "The prophet Ezekiel's visions in exile, including the valley of dry bones."),
    "DAN": ([], "Daniel in Babylon, the lions' den, and visions of the future. Catholic Bibles include Susanna and Bel and the Dragon."),
    "HOS": (["Osee"], "The prophet Hosea's faithful love for an unfaithful wife, a picture of God's love for Israel."),
    "JOL": ([], "The prophet Joel calls the people back to God and promises the outpouring of his Spirit."),
    "AMO": ([], "The shepherd-prophet Amos demands justice for the poor."),
    "OBA": (["Abdias"], "The shortest book of the Old Testament: a prophecy against Edom."),
    "JON": (["Jonas"], "The reluctant prophet Jonah, the great fish, and God's mercy to Nineveh."),
    "MIC": (["Micheas"], "The prophet Micah: \"Do justice, love kindness, and walk humbly with your God,\" and a ruler from Bethlehem."),
    "NAM": ([], "A prophecy of the fall of Nineveh, the Assyrian capital."),
    "HAB": (["Habacuc"], "The prophet Habakkuk asks why evil prospers; \"the just shall live by faith.\""),
    "ZEP": (["Sophonias"], "The prophet Zephaniah announces the day of the Lord and the remnant who will be saved."),
    "HAG": (["Aggeus"], "The prophet Haggai urges the returned exiles to rebuild the Temple."),
    "ZEC": (["Zacharias"], "The prophet Zechariah's visions, and a king who comes humble, riding on a donkey."),
    "MAL": (["Malachias"], "The last of the prophets, who promises a messenger to prepare the way of the Lord."),
    "MAT": ([], "The Gospel of Matthew: Jesus as the promised Messiah, with the Sermon on the Mount."),
    "MRK": ([], "The Gospel of Mark, the shortest Gospel, moving quickly to the cross and the empty tomb."),
    "LUK": ([], "The Gospel of Luke, with the infancy of Jesus and parables like the Prodigal Son."),
    "JHN": ([], "The Gospel of John: \"In the beginning was the Word,\" with Jesus' signs and long discourses."),
    "ACT": (["Acts"], "The early Church, from the coming of the Holy Spirit to Paul's journeys and arrival in Rome."),
    "ROM": ([], "Paul's letter to the Christians in Rome on sin, grace, faith, and life in the Spirit."),
    "1CO": ([], "Paul's letter to Corinth on divisions in the church, the Eucharist, love, and the resurrection."),
    "2CO": ([], "Paul defends his ministry to the Corinthians and speaks of strength in weakness."),
    "GAL": ([], "Paul's letter on freedom in Christ and justification by faith."),
    "EPH": ([], "A letter on the Church as the body of Christ, united in him."),
    "PHP": ([], "Paul's letter of joy from prison, with the hymn of Christ who emptied himself."),
    "COL": ([], "A letter on Christ as the image of the invisible God, above every power."),
    "1TH": ([], "Paul's earliest letter, encouraging a young church and speaking of the Lord's return."),
    "2TH": ([], "A second letter to Thessalonica about the Lord's coming and steady work in the meantime."),
    "1TI": ([], "Paul's advice to Timothy on leading the church at Ephesus."),
    "2TI": ([], "Paul's last letter, written from prison, urging Timothy to keep the faith."),
    "TIT": ([], "Paul's advice to Titus on leading the church in Crete."),
    "PHM": ([], "A short letter asking Philemon to welcome back the slave Onesimus as a brother."),
    "HEB": ([], "A sermon on Christ as the great high priest and the new covenant."),
    "JAS": ([], "Practical teaching: \"faith without works is dead.\""),
    "1PE": ([], "A letter of hope for Christians suffering for their faith."),
    "2PE": ([], "A letter warning against false teachers and waiting for the Lord's coming."),
    "1JN": ([], "\"God is love\": a letter on love, truth, and life in Christ."),
    "2JN": ([], "A short letter urging love and warning against deceivers."),
    "3JN": ([], "A short letter praising hospitality to traveling missionaries."),
    "JUD": ([], "A short letter urging Christians to contend for the faith."),
    "REV": (["Apocalypse"], "Visions given to John of Christ's victory, the heavenly worship, and the new Jerusalem."),
}


def seed(conn: Connection) -> dict[str, int]:
    for code, (names, description) in BOOKS.items():
        conn.execute(text("UPDATE canon_books SET other_names = :n, description = :d WHERE code = :c"),
                     {"n": names, "d": description, "c": code})
    books = dict(conn.execute(text("SELECT code, name FROM canon_books")).all())
    chapters = conn.execute(text("""
        SELECT DISTINCT book_code, chapter FROM local_verses WHERE translation_code = 'DRC' ORDER BY 1, 2
    """)).all()
    rows = [{"b": r.book_code, "c": r.chapter,
             "label": f"{'Psalm' if books[r.book_code] == 'Psalms' else books[r.book_code]} {r.chapter}"}
            for r in chapters if r.book_code in books]
    if rows:
        conn.execute(text("""
            INSERT INTO scripture_passages (book_code, chapter_start, versification, canonical_reference)
            VALUES (:b, :c, 'hebrew', :label)
            ON CONFLICT DO NOTHING
        """), rows)
    return {"books": len(BOOKS), "chapters": len(rows)}


def main() -> None:
    from app.core.database import engine

    with engine.begin() as conn:
        print(seed(conn))


if __name__ == "__main__":
    main()
