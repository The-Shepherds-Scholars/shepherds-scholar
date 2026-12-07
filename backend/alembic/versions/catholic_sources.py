"""Catholic sources: the Catholic Encyclopedia replaces Easton's, the NLT becomes its Catholic Edition,
and the GNT is turned off.

    people.dictionary_text           dropped. It held Easton's Bible Dictionary (1897), by a
                                     Presbyterian minister, whose entries sometimes go against
                                     Catholic teaching (on Mary, for example)
    people.known_for                 a short line saying who the person is, for telling apart people
                                     who share a name ("Son of Ahaz"). Built by the Theographic
                                     import from parents and spouses; a hand-written description,
                                     where there is one, is used first
    people.catholic_encyclopedia_id  the person's article in the Catholic Encyclopedia (1913, public
                                     domain), as Wikidata's P3241 gives it (04642b is David). The site
                                     links to it at New Advent

Bible translations from API.Bible. Both were Protestant editions, without the deuterocanonical books:
  * NLT now points at API.Bible's "New Living Translation Catholic Edition" (b907c8622b59a1f7-01),
    which has the deuterocanonical books (imprimatur: Oswald Cardinal Gracias, 2015; not for
    liturgical use). Its code stays NLT so nothing else changes.
  * GNT is turned off (enabled = FALSE). The site had the Protestant edition (-02). API.Bible also has
    a Catholic interconfessional edition, the "US Version" (61fd76eafa1577c2-01), which could replace it.
Cached text for both is deleted, so nothing from the old editions is served.

The copyright notice is the line API.Bible returns for b907c8622b59a1f7-01 (checked December 7,
2026), and the citation uses its name, year, and holder in the format of api_bible_citations.py.
API.Bible files this Bible's Esther and Daniel as Greek Esther and Greek Daniel (ESG, DAG); see
BOOK_CODES in app/services/api_bible.py.

Revision ID: catholic_sources
Revises: books
"""

from alembic import op
from sqlalchemy import text

revision = "catholic_sources"
down_revision = "books"
branch_labels = None
depends_on = None

_NAME = "Holy Bible, New Living Translation Catholic Edition"
_YEARS = "2016"
NLT_CATHOLIC = {
    "name": "New Living Translation, Catholic Edition",
    "id": "b907c8622b59a1f7-01",
    # As API.Bible returns it, word for word.
    "notice": (f"{_NAME}, copyright © {_YEARS} by Tyndale House Foundation. All rights reserved. Used by "
               "permission of Tyndale House Publishers, Carol Stream, Illinois 60188. All rights reserved."),
    # The format in api_bible_citations.py.
    "citation": (f"Scripture quotations marked NLT are taken from the {_NAME}, Copyright © {_YEARS} by Tyndale "
                 "House Foundation. Used by permission. All rights reserved. The NLT text may not be quoted in any "
                 "publication made available to the public by a Creative Commons license. The NLT may not be "
                 "translated into any other language. Website: https://www.tyndale.com"),
    "short": f"NLT © {_YEARS} Tyndale House Foundation. All rights reserved.",
}


def upgrade() -> None:
    op.execute("""
        ALTER TABLE people
            DROP COLUMN dictionary_text,
            ADD COLUMN known_for TEXT,
            ADD COLUMN catholic_encyclopedia_id VARCHAR(8) CHECK (catholic_encyclopedia_id ~ '^[0-9]{5}[a-z]$')
    """)
    op.execute("DELETE FROM passage_cache WHERE translation_code IN ('NLT', 'GNT')")
    op.execute("UPDATE bible_translations SET enabled = FALSE WHERE code = 'GNT'")
    op.get_bind().execute(text("""
        UPDATE bible_translations
        SET name = :name, api_bible_id = :id, includes_deuterocanon = TRUE, copyright_notice = :notice,
            citation = :citation, citation_short = :short, enabled = TRUE
        WHERE code = 'NLT'
    """), NLT_CATHOLIC)


def downgrade() -> None:
    op.execute("DELETE FROM passage_cache WHERE translation_code = 'NLT'")
    op.execute("""UPDATE bible_translations SET name = 'New Living Translation', api_bible_id = 'd6e14a625393b4da-01',
                  includes_deuterocanon = FALSE WHERE code = 'NLT'""")
    op.execute("UPDATE bible_translations SET enabled = TRUE WHERE code = 'GNT'")
    op.execute("""
        ALTER TABLE people
            DROP COLUMN catholic_encyclopedia_id,
            DROP COLUMN known_for,
            ADD COLUMN dictionary_text TEXT
    """)
