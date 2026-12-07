"""Catholic corrections and additions to the Theographic import. Read by scripts.import_theographic,
so they are applied again every week and never undone by a re-import.

Theographic Bible Metadata is built on the 66-book Protestant Bible, with entries from Easton's
Bible Dictionary (1897), by a Presbyterian minister. The site follows the Catholic Bible and the
Church's teaching, so this file:

  * NAMES: renames people whose Theographic name takes a side the Church doesn't. Theographic calls
    one man "James (Brother of Jesus)" and lists him, Jude, Joses, and Simon as children of Mary and
    Joseph. The Church teaches that Mary remained a virgin, so the "brethren of the Lord" were
    relatives of Jesus. Their descriptions are in scripts/seed_evidence.py.
  * NOT_PARENTS: parent links the import ignores, for the same reason.
  * CATHOLIC_ENCYCLOPEDIA: links each person to their article in the Catholic Encyclopedia (1913,
    public domain), in place of Easton's. Matched through Wikidata's "Catholic Encyclopedia ID"
    (P3241) and checked by hand, person by person. Only confident matches are listed.
  * DEUTEROCANON_CHAPTERS: chapters of the deuterocanonical books (and the Greek parts of Esther
    and Daniel) that name people Theographic knows only from the other books, such as the praise
    of the ancestors in Sirach 44-50. Whole chapters, as in scripts/seed_deuterocanon.py, because
    Douay-Rheims verse numbers differ in these books. Each was checked against the Douay-Rheims
    text for the person's name there (Ezechias, Jeremias, Mardochai, Jesus son of Josedec...).

Keys are Theographic ids (personLookup), which don't change when names do.
"""

NAMES = {
    "james_719": "James (brother of the Lord)",  # Theographic: "James (Brother of Jesus)"; Galatians 1:19
    "joseph_1715": "Joseph (husband of Mary)",   # Theographic: "Joseph (Mary's Husband)"
}

# child -> parents whose link isn't used. Theographic lists these four as Mary and Joseph's sons;
# Joseph as Jesus's father (he was his foster father); and Heli as Mary's father (Luke 3:23 calls
# Joseph "the son of Heli"; tradition names Mary's parents Joachim and Anne).
BRETHREN_OF_THE_LORD = ("james_719", "jude_1756", "joses_1721", "simon_2747")
NOT_PARENTS = {
    **{child: {"mary_1938", "joseph_1715"} for child in BRETHREN_OF_THE_LORD},
    "jesus_905": {"joseph_1715"},
    "mary_1938": {"heli_1484"},
}

CATHOLIC_ENCYCLOPEDIA = {
    "aaron_1": "01003a",  # Aaron
    "apollyon_2": "01005a",  # Apollyon
    "abel_13": "01035c",  # Abel
    "abiathar_20": "01043a",  # Abiathar
    "abishai_50": "01044c",  # Abishai
    "abner_57": "01045a",  # Abner
    "abraham_58": "01051a",  # Abraham
    "absalom_59": "01058c",  # Absalom
    "achaicus_60": "01101d",  # Achaicus
    "adam_78": "01132a",  # Adam
    "agabus_107": "01200a",  # Agabus
    "ahasuerus_117": "02005c",  # Ahasuerus
    "ahikam_141": "01232d",  # Ahikam
    "amalek_197": "01377c",  # Amalek
    "amraphel_244": "01441a",  # Amraphel
    "andrew_264": "01471a",  # Andrew
    "annas_269": "01536a",  # Annas
    "asenath_335": "01774c",  # Asenath
    "asher_337": "01774d",  # Asher
    "balaam_593": "02214b",  # Balaam
    "barak_401": "02281a",  # Barak
    "barnabas_1722": "02300a",  # Barnabas
    "bartholomew_405": "02313c",  # Bartholomew
    "belshazzar_437": "02226c",  # Belshazzar
    "caiaphas_532": "03143b",  # Caiaphas
    "cleophas_950": "04048b",  # Cleophas
    "crescens_960": "04484b",  # Crescens
    "cush_962": "04575c",  # Cush (son of Ham)
    "dan_973": "04615c",  # Dan
    "david_994": "04642b",  # David
    "delilah_1005": "04605a",  # Delilah
    "elisha_1153": "05386c",  # Elisha
    "elymas_403": "02296a",  # Elymas
    "esau_1216": "05527c",  # Esau (Edom)
    "esther_1343": "05549a",  # Esther
    "ezekiel_1237": "05737b",  # Ezekiel
    "gideon_1314": "06402c",  # Gideon
    "habakkuk_1334": "07097a",  # Habakkuk
    "haggai_1349": "01209d",  # Haggai
    "haggith_1353": "07106a",  # Haggith
    "ham_1359": "03566b",  # Ham
    "herodias_1507": "07292a",  # Herodias
    "hosea_1555": "11337a",  # Hosea
    "hushai_1577": "03765a",  # Hushai
    "isaac_616": "08175a",  # Isaac
    "isaiah_617": "08179b",  # Isaiah
    "jephthah_839": "08333b",  # Jephthah
    "jesus_905": "08374c",  # Jesus Christ
    "jezebel_1605": "08404a",  # Jezebel
    "john_1677": "08492a",  # John the Apostle
    "john_1676": "08486b",  # John the Baptist
    "jonah_1689": "08497b",  # Jonah
    "judas_1760": "08539a",  # Judas Iscariot
    "lemuel_1817": "08771a",  # Lemuel
    "lot_1830": "09366a",  # Lot
    "malachi_1899": "09562b",  # Malachi
    "malchus_1916": "09566b",  # Malchus
    "mark_1679": "09672c",  # John Mark
    "martha_1937": "09721b",  # Martha
    "matthew_1971": "10056b",  # Matthew
    "matthias_1972": "10066a",  # Matthias
    "melchisedec_1991": "10156b",  # Melchisedec
    "menahem_1996": "09583a",  # Menahem
    "methuselah_2042": "10048b",  # Methuselah
    "micaiah_2054": "10277c",  # Micaiah
    "moses_2108": "10596a",  # Moses
    "nahum_2145": "10670a",  # Nahum
    "naphtali_2149": "10749a",  # Naphtali
    "nicodemus_2204": "11066b",  # Nicodemus
    "nimrod_2206": "10741a",  # Nimrod
    "paul_2479": "11567b",  # Paul
    "philemon_2342": "11797b",  # Philemon
    "philip_2344": "11799a",  # Philip the Apostle
    "rachel_2386": "12630a",  # Rachel
    "peter_2745": "11744a",  # Simon Peter
    "samson_2468": "13423a",  # Samson
    "shem_2613": "13693a",  # Shem
    "solomon_2762": "14135b",  # Solomon
    "thomas_2851": "14658b",  # Thomas
    "tychicus_2885": "15106c",  # Tychicus
    "zebulun_3002": "15739b",  # Zebulun
    "adonijah_97": "01146b",  # Adonijah
    "ahab_113": "01101b",  # Ahab
    "ahaz_118": "01101e",  # Ahaz
    "ahimaaz_144": "01102c",  # Ahimaaz
    "amos_238": "01435a",  # Amos
    "benjamin_463": "02480b",  # Benjamin (patriarch)
    "deborah_997": "04663a",  # Deborah
    "eleazar_1062": "05373b",  # Eleazar
    "enoch_1192": "07218a",  # Enoch (father of Methuselah)
    "gad_1263": "06331b",  # Gad
    "hezekiah_1512": "05737a",  # Hezekiah
    "ishmael_630": "08192a",  # Ishmael (Son of Hagar)
    "israel_682": "08261a",  # Jacob (Israel)
    "jehoshaphat_808": "08502c",  # Jehoshaphat
    "jeremiah_853": "08334a",  # Jeremiah
    "joel_1660": "08419a",  # Joel
    "joseph_1710": "08506a",  # Joseph (son of Jacob)
    "joseph_1716": "08520a",  # Joseph (of Arimathea)
    "joseph_1715": "08504a",  # Joseph (Mary's Husband)
    "josiah_1730": "08523a",  # Josiah
    "judah_1751": "08536a",  # Judah (patriarch)
    "lazarus_1812": "09097a",  # Lazarus
    "mary_1938": "15464b",  # Mary (Mother of Jesus)
    "mary_1941": "09749a",  # Mary (Mother of John Mark)
    "mary_1940": "09748b",  # Mary (wife of Cleophas)
    "mary_1942": "09749b",  # Mary (of Rome)
    "michael_2068": "10275b",  # Michael
    "noah_2210": "11088a",  # Noah
    "obadiah_2226": "01030b",  # Obadiah
    "sarah_2473": "13468a",  # Sarah
    "saul_2478": "13486d",  # Saul
    "uzziah_375": "11379a",  # Uzziah
    "zechariah_3016": "15741b",  # Zechariah
    "simeon_2742": "13794c",  # Simeon
    "ahithophel_162": "01102e",  # Ahithophel
    "elisabeth_1152": "05387b",  # Elisabeth
    "cornelius_956": "04375b",  # Cornelius
    "jeroboam_872": "08340a",  # Jeroboam
    "pilate_2365": "12083c",  # Pontius Pilate
    "james_718": "08280a",  # James (Son of Alphaeus)
    "james_717": "08279b",  # James (Son of Zebedee)
    "simon_2746": "13796b",  # Simon Zelotes
    "james_719": "02767a",  # James (Brother of Jesus)
    "jude_1756": "02767a",  # Jude
    "joses_1721": "02767a",  # Joses
    "simon_2747": "02767a",  # Simon
}

# Douay-Rheims names in comments where they differ.
DEUTEROCANON_CHAPTERS = {
    "adam_78": [("SIR", 49)],
    "seth_2504": [("SIR", 49)],
    "shem_2613": [("SIR", 49)],  # Sem
    "enoch_1192": [("SIR", 44), ("SIR", 49)],  # Henoch
    "noah_2210": [("SIR", 44)],  # Noe
    "abraham_58": [("SIR", 44), ("1MA", 2)],
    "isaac_616": [("SIR", 44)],
    "israel_682": [("SIR", 44)],  # Jacob
    "joseph_1710": [("SIR", 49), ("1MA", 2)],
    "moses_2108": [("SIR", 45), ("2MA", 2)],
    "aaron_1": [("SIR", 45)],
    "phinehas_2349": [("SIR", 45), ("1MA", 2)],  # Phinees
    "joshua_1727": [("SIR", 46), ("1MA", 2)],  # Josue, called Jesus son of Nave
    "caleb_537": [("SIR", 46), ("1MA", 2)],
    "samuel_2469": [("SIR", 46)],
    "nathan_2153": [("SIR", 47)],
    "david_994": [("SIR", 47), ("1MA", 2)],
    "solomon_2762": [("WIS", 9), ("SIR", 47), ("2MA", 2)],  # Wisdom 9: the king's prayer for wisdom
    "rehoboam_2412": [("SIR", 47)],  # Roboam
    "jeroboam_872": [("SIR", 47)],
    "elijah_1131": [("SIR", 48), ("1MA", 2)],  # Elias
    "elisha_1153": [("SIR", 48)],  # Eliseus
    "hezekiah_1512": [("SIR", 48)],  # Ezechias
    "isaiah_617": [("SIR", 48)],  # Isaias
    "josiah_1730": [("SIR", 49)],  # Josias
    "jeremiah_853": [("SIR", 49), ("BAR", 6), ("2MA", 2), ("2MA", 15)],  # Jeremias
    "ezekiel_1237": [("SIR", 49)],  # Ezechiel
    "zerubbabel_3054": [("SIR", 49)],  # Zorobabel
    "joshua_893": [("SIR", 49)],  # Jesus son of Josedec, the high priest
    "nehemiah_2172": [("SIR", 49), ("2MA", 1)],  # Nehemias
    "baruch_410": [("BAR", 1)],
    "jehoiachin_791": [("BAR", 1)],  # Jechonias
    "nebuchadnezzar_2167": [("JDT", 1), ("JDT", 2), ("BAR", 1)],  # Nabuchodonosor
    "belshazzar_437": [("BAR", 1)],  # Balthasar
    "shalmaneser_2529": [("TOB", 1)],  # Salmanasar
    "sennacherib_2489": [("TOB", 1)],
    "ahasuerus_117": [("EST", 12), ("EST", 13), ("EST", 16)],  # Artaxerxes in these chapters
    "mordecai_2107": [("EST", 11), ("EST", 12), ("EST", 13)],  # Mardochai
    "esther_1343": [("EST", 14), ("EST", 15)],
    "haman_1360": [("EST", 12), ("EST", 13), ("EST", 16)],  # Aman
    "daniel_975": [("DAN", 13), ("DAN", 14), ("1MA", 2)],
    "azariah_545": [("1MA", 2)],  # Azarias, who prays in the furnace in Daniel 3
    "shadrach_1398": [("1MA", 2)],  # Ananias
    "meshach_2092": [("1MA", 2)],  # Misael
    "cyrus_968": [("DAN", 13)],  # Daniel 13:65
    "habakkuk_1334": [("DAN", 14)],  # Habacuc, carried to Babylon to feed Daniel
}
