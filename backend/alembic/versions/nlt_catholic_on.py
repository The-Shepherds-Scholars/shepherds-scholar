"""Turn on the NLT Catholic Edition where catholic_sources ran in its first version.

The first version of catholic_sources (commit e5f1151) turned the NLT and GNT off. It was then changed
(commit a107a2a) to point the NLT at the Catholic Edition and keep it on instead, but a database that had
already run the first version never re-runs it, so the live site kept the NLT off and the "Read in
modern English" button got "Translation 'NLT' is not available".

This applies the second version's NLT change again. It's safe to run on a database that ran either
version: the values are the same, and cached NLT text is deleted only if it came from another edition.

Revision ID: nlt_catholic_on
Revises: catholic_sources
"""

from alembic import op
from sqlalchemy import text

revision = "nlt_catholic_on"
down_revision = "catholic_sources"
branch_labels = None
depends_on = None

# The same values as NLT_CATHOLIC in catholic_sources.py (copied: migrations can't import each other).
_NAME = "Holy Bible, New Living Translation Catholic Edition"
_YEARS = "2016"
NLT_CATHOLIC = {
    "name": "New Living Translation, Catholic Edition",
    "id": "b907c8622b59a1f7-01",
    "notice": (f"{_NAME}, copyright © {_YEARS} by Tyndale House Foundation. All rights reserved. Used by "
               "permission of Tyndale House Publishers, Carol Stream, Illinois 60188. All rights reserved."),
    "citation": (f"Scripture quotations marked NLT are taken from the {_NAME}, Copyright © {_YEARS} by Tyndale "
                 "House Foundation. Used by permission. All rights reserved. The NLT text may not be quoted in any "
                 "publication made available to the public by a Creative Commons license. The NLT may not be "
                 "translated into any other language. Website: https://www.tyndale.com"),
    "short": f"NLT © {_YEARS} Tyndale House Foundation. All rights reserved.",
}


def upgrade() -> None:
    bind = op.get_bind()
    # Cached text from any other edition must not be served as the Catholic Edition.
    bind.execute(text("""
        DELETE FROM passage_cache
        WHERE translation_code = 'NLT'
          AND EXISTS (SELECT 1 FROM bible_translations WHERE code = 'NLT' AND api_bible_id IS DISTINCT FROM :id)
    """), NLT_CATHOLIC)
    bind.execute(text("""
        UPDATE bible_translations
        SET name = :name, api_bible_id = :id, includes_deuterocanon = TRUE, copyright_notice = :notice,
            citation = :citation, citation_short = :short, enabled = TRUE
        WHERE code = 'NLT'
    """), NLT_CATHOLIC)
    bind.execute(text("UPDATE bible_translations SET enabled = FALSE WHERE code = 'GNT'"))


def downgrade() -> None:
    # Nothing to undo: catholic_sources' downgrade restores the earlier NLT.
    pass
