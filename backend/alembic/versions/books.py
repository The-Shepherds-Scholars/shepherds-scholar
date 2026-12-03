"""Books of the Bible as pages: a slug, other names, and a short description for each of the 73.

    slug          the page address, from the book's name (genesis, 1-samuel, song-of-songs)
    other_names   other names readers know it by, including the Douay-Rheims names
                  (1 Samuel = 1 Kings, 1 Kings = 3 Kings, Sirach = Ecclesiasticus, Revelation =
                  Apocalypse), so Search finds the book by either
    description   one or two sentences on what the book is. A draft until checked
    notes_status  draft or checked

scripts.seed_books fills these in and stores a whole-chapter passage for every chapter, so a
book's page can open any chapter in the Douay-Rheims.

Revision ID: books
Revises: people_events
"""

from alembic import op

revision = "books"
down_revision = "people_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE canon_books
            ADD COLUMN slug         VARCHAR(60) UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
            ADD COLUMN other_names  TEXT[] NOT NULL DEFAULT '{}',
            ADD COLUMN description  TEXT,
            ADD COLUMN notes_status VARCHAR(10) NOT NULL DEFAULT 'draft'
                                    CHECK (notes_status IN ('draft', 'checked'))
    """)
    # Every book gets its slug now, so pages work even before the seed runs.
    op.execute("""
        UPDATE canon_books SET slug = trim(both '-' from regexp_replace(lower(name), '[^a-z0-9]+', '-', 'g'))
    """)
    op.execute("ALTER TABLE canon_books ALTER COLUMN slug SET NOT NULL")


def downgrade() -> None:
    op.execute("ALTER TABLE canon_books DROP COLUMN notes_status, DROP COLUMN description, "
               "DROP COLUMN other_names, DROP COLUMN slug")
