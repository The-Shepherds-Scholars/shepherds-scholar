"""Catholic sources: the Catholic Encyclopedia replaces Easton's, and the NLT and GNT are turned off.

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

The New Living Translation and Good News Translation are turned off (enabled = FALSE), and their
cached text is deleted. Both are Protestant editions without the deuterocanonical books. The site
shows the Douay-Rheims everywhere, so visitors only saw them named on the Sources page. They can
be turned back on, or swapped for Catholic editions if API.Bible offers them
(scripts/list_api_bible_translations.py lists what it has).

Revision ID: catholic_sources
Revises: books
"""

from alembic import op

revision = "catholic_sources"
down_revision = "books"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE people
            DROP COLUMN dictionary_text,
            ADD COLUMN known_for TEXT,
            ADD COLUMN catholic_encyclopedia_id VARCHAR(8) CHECK (catholic_encyclopedia_id ~ '^[0-9]{5}[a-z]$')
    """)
    op.execute("UPDATE bible_translations SET enabled = FALSE WHERE code IN ('NLT', 'GNT')")
    op.execute("DELETE FROM passage_cache WHERE translation_code IN ('NLT', 'GNT')")


def downgrade() -> None:
    op.execute("UPDATE bible_translations SET enabled = TRUE WHERE code IN ('NLT', 'GNT')")
    op.execute("""
        ALTER TABLE people
            DROP COLUMN catholic_encyclopedia_id,
            DROP COLUMN known_for,
            ADD COLUMN dictionary_text TEXT
    """)
