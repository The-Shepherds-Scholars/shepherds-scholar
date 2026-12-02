"""Artifact context: a find from the world of the Bible, or from the faith's later spread.

    biblical  the world the Bible describes (the default; every artifact before this migration)
    spread    Christianity spreading after Bible times, such as the Nestorian Stele in China (781).
              Shown only on the map's "today" side, and never evidence for a biblical claim.

The evidence rule from the artifacts migration is extended: only an accepted, biblical artifact
can "state" or "support" a claim. A spread find can still give background to one.

Revision ID: artifact_context
Revises: artifacts
"""

from alembic import op

revision = "artifact_context"
down_revision = "artifacts"
branch_labels = None
depends_on = None

FUNCTION = """
    CREATE OR REPLACE FUNCTION check_artifact_evidence() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF TG_TABLE_NAME = 'claim_artifacts' THEN
            IF NEW.evidence_role IN ('states', 'supports') AND EXISTS (
                SELECT 1 FROM artifacts WHERE id = NEW.artifact_id
                  AND (authenticity <> 'accepted' OR context <> 'biblical')
            ) THEN
                RAISE EXCEPTION 'Only an accepted artifact from the world of the Bible can % a claim',
                    NEW.evidence_role;
            END IF;
        ELSIF (NEW.authenticity <> 'accepted' OR NEW.context <> 'biblical') AND EXISTS (
            SELECT 1 FROM claim_artifacts
            WHERE artifact_id = NEW.id AND evidence_role IN ('states', 'supports')
        ) THEN
            RAISE EXCEPTION 'Artifact % supports a claim; change those links before marking it % (%)',
                NEW.slug, NEW.authenticity, NEW.context;
        END IF;
        RETURN NEW;
    END;
    $$
"""

ORIGINAL_FUNCTION = """
    CREATE OR REPLACE FUNCTION check_artifact_evidence() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF TG_TABLE_NAME = 'claim_artifacts' THEN
            IF NEW.evidence_role IN ('states', 'supports') AND EXISTS (
                SELECT 1 FROM artifacts WHERE id = NEW.artifact_id AND authenticity <> 'accepted'
            ) THEN
                RAISE EXCEPTION 'Only an accepted artifact can % a claim', NEW.evidence_role;
            END IF;
        ELSIF NEW.authenticity <> 'accepted' AND EXISTS (
            SELECT 1 FROM claim_artifacts
            WHERE artifact_id = NEW.id AND evidence_role IN ('states', 'supports')
        ) THEN
            RAISE EXCEPTION 'Artifact % supports a claim; change those links before marking it %',
                NEW.slug, NEW.authenticity;
        END IF;
        RETURN NEW;
    END;
    $$
"""


def upgrade() -> None:
    op.execute("""
        ALTER TABLE artifacts ADD COLUMN context TEXT NOT NULL DEFAULT 'biblical'
            CONSTRAINT artifacts_context_check CHECK (context IN ('biblical', 'spread'))
    """)
    op.execute(FUNCTION)
    op.execute("DROP TRIGGER trg_artifacts_evidence ON artifacts")
    op.execute("CREATE TRIGGER trg_artifacts_evidence BEFORE UPDATE OF authenticity, context ON artifacts "
               "FOR EACH ROW EXECUTE FUNCTION check_artifact_evidence()")


def downgrade() -> None:
    op.execute("DROP TRIGGER trg_artifacts_evidence ON artifacts")
    op.execute("CREATE TRIGGER trg_artifacts_evidence BEFORE UPDATE OF authenticity ON artifacts "
               "FOR EACH ROW EXECUTE FUNCTION check_artifact_evidence()")
    op.execute(ORIGINAL_FUNCTION)
    op.execute("ALTER TABLE artifacts DROP COLUMN context")
