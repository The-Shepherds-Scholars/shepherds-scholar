"""People and events from Theographic Bible Metadata, and evidence for them from outside the Bible.

Theographic (https://github.com/robertrouse/theographic-bible-metadata, CC BY-SA 4.0) lists every
person named in the Bible (about 3,000) and about 500 events, with their verses.
scripts.import_theographic loads them. Their dates are left out on purpose: Theographic dates by
a 17th-century chronology (Creation in 4003 BC), which the site doesn't present as history.

people
  data_source    curated (hand-written) or theographic (imported, matched by source_ref)
  source_ref     Theographic's personLookup, such as caiaphas_532
  dictionary_text  the person's entry in Easton's Bible Dictionary (1897, public domain), as
                 Theographic supplies it. Shown labeled as an 1897 dictionary, not as checked fact.
  verse_count    how many verses name the person
  notes_status   draft or checked, for the hand-written description
  image_*        an artwork from Wikimedia Commons, chosen by Wikidata (P18). Never evidence, and
                 never shown without its license and a link to its Commons page.

events
  summary and era_id become optional: imported events have neither yet.
  data_source, source_ref (Theographic's eventID)
  bible_order    where the event starts in the Bible (Theographic's verseSort, 1001001 = Genesis
                 1:1), so events can be listed in Bible order without dates.

New tables, for evidence about people (evidence about events goes through claims, as before):
  person_passages   verses that name a person
  person_artifacts  finds that bear on a person (the Pilate Stone names Pontius Pilate)
  person_sources    ancient texts that do (Josephus writes about Caiaphas)

sources.slug and claims.slug give hand-written rows a stable key, so the seed script can be re-run.

The evidence rule extends to people: only an accepted artifact from the world of the Bible can
"state" or "support" something about a person.

Revision ID: people_events
Revises: artifact_context
"""

from alembic import op

revision = "people_events"
down_revision = "artifact_context"
branch_labels = None
depends_on = None

EVIDENCE_ROLES = "('states', 'supports', 'contextualizes', 'challenges', 'discusses')"
SLUG = "CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$')"

FUNCTION = """
    CREATE OR REPLACE FUNCTION check_artifact_evidence() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF TG_TABLE_NAME IN ('claim_artifacts', 'person_artifacts') THEN
            IF NEW.evidence_role IN ('states', 'supports') AND EXISTS (
                SELECT 1 FROM artifacts WHERE id = NEW.artifact_id
                  AND (authenticity <> 'accepted' OR context <> 'biblical')
            ) THEN
                RAISE EXCEPTION 'Only an accepted artifact from the world of the Bible can % something',
                    NEW.evidence_role;
            END IF;
        ELSIF (NEW.authenticity <> 'accepted' OR NEW.context <> 'biblical') AND (
            EXISTS (SELECT 1 FROM claim_artifacts
                    WHERE artifact_id = NEW.id AND evidence_role IN ('states', 'supports'))
            OR EXISTS (SELECT 1 FROM person_artifacts
                       WHERE artifact_id = NEW.id AND evidence_role IN ('states', 'supports'))
        ) THEN
            RAISE EXCEPTION 'Artifact % is used as evidence; change those links before marking it % (%)',
                NEW.slug, NEW.authenticity, NEW.context;
        END IF;
        RETURN NEW;
    END;
    $$
"""

# From artifact_context, restored on downgrade.
PREVIOUS_FUNCTION = """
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


def upgrade() -> None:
    op.execute("""
        ALTER TABLE people
            ADD COLUMN data_source      VARCHAR(12) NOT NULL DEFAULT 'curated'
                                        CHECK (data_source IN ('curated', 'theographic')),
            ADD COLUMN source_ref       VARCHAR(80),
            ADD COLUMN dictionary_text  TEXT,
            ADD COLUMN verse_count      INTEGER NOT NULL DEFAULT 0 CHECK (verse_count >= 0),
            ADD COLUMN notes_status     VARCHAR(10) NOT NULL DEFAULT 'draft'
                                        CHECK (notes_status IN ('draft', 'checked')),
            ADD COLUMN image_url        TEXT,
            ADD COLUMN image_license    VARCHAR(120),
            ADD COLUMN image_credit     TEXT,
            ADD COLUMN image_source_url TEXT,
            ADD COLUMN created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
            ADD COLUMN updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
            ADD CONSTRAINT people_image_credit_check
                CHECK (image_url IS NULL OR (image_license IS NOT NULL AND image_source_url IS NOT NULL))
    """)
    op.execute("CREATE UNIQUE INDEX uq_people_source_ref ON people (data_source, source_ref) WHERE source_ref IS NOT NULL")
    op.execute("CREATE UNIQUE INDEX uq_people_wikidata ON people (wikidata_id) WHERE wikidata_id IS NOT NULL")
    op.execute("CREATE TRIGGER trg_people_updated BEFORE UPDATE ON people "
               "FOR EACH ROW EXECUTE FUNCTION set_updated_at()")

    op.execute("""
        ALTER TABLE events
            ALTER COLUMN summary DROP NOT NULL,
            ALTER COLUMN era_id DROP NOT NULL,
            ADD COLUMN data_source VARCHAR(12) NOT NULL DEFAULT 'curated'
                                   CHECK (data_source IN ('curated', 'theographic')),
            ADD COLUMN source_ref  VARCHAR(20),
            ADD COLUMN bible_order INTEGER
    """)
    op.execute("CREATE UNIQUE INDEX uq_events_source_ref ON events (data_source, source_ref) WHERE source_ref IS NOT NULL")
    op.execute("CREATE INDEX idx_events_bible_order ON events (bible_order)")

    op.execute(f"ALTER TABLE sources ADD COLUMN slug VARCHAR(120) UNIQUE {SLUG}")
    op.execute(f"ALTER TABLE claims ADD COLUMN slug VARCHAR(120) UNIQUE {SLUG}")

    op.execute("""
        CREATE TABLE person_passages (
            person_id  UUID NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            passage_id UUID NOT NULL REFERENCES scripture_passages(id) ON DELETE RESTRICT,
            sort_order SMALLINT NOT NULL DEFAULT 0,
            PRIMARY KEY (person_id, passage_id)
        )
    """)
    op.execute(f"""
        CREATE TABLE person_artifacts (
            person_id     UUID NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            artifact_id   UUID NOT NULL REFERENCES artifacts(id) ON DELETE RESTRICT,
            evidence_role VARCHAR(20) NOT NULL CHECK (evidence_role IN {EVIDENCE_ROLES}),
            annotation    TEXT,
            PRIMARY KEY (person_id, artifact_id)
        )
    """)
    op.execute("CREATE INDEX idx_person_artifacts_artifact ON person_artifacts (artifact_id)")
    op.execute(f"""
        CREATE TABLE person_sources (
            person_id     UUID NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            source_id     UUID NOT NULL REFERENCES sources(id) ON DELETE RESTRICT,
            evidence_role VARCHAR(20) NOT NULL CHECK (evidence_role IN {EVIDENCE_ROLES}),
            locator       VARCHAR(120),
            annotation    TEXT,
            PRIMARY KEY (person_id, source_id)
        )
    """)
    op.execute("CREATE INDEX idx_person_sources_source ON person_sources (source_id)")

    op.execute(FUNCTION)
    op.execute("CREATE TRIGGER trg_person_artifacts_evidence BEFORE INSERT OR UPDATE ON person_artifacts "
               "FOR EACH ROW EXECUTE FUNCTION check_artifact_evidence()")


def downgrade() -> None:
    op.execute("DROP TABLE person_sources")
    op.execute("DROP TABLE person_artifacts")
    op.execute("DROP TABLE person_passages")
    op.execute(PREVIOUS_FUNCTION)
    op.execute("ALTER TABLE claims DROP COLUMN slug")
    op.execute("ALTER TABLE sources DROP COLUMN slug")
    op.execute("DELETE FROM events WHERE data_source = 'theographic'")
    op.execute("DROP INDEX uq_events_source_ref")
    op.execute("DROP INDEX idx_events_bible_order")
    op.execute("""
        ALTER TABLE events
            DROP COLUMN bible_order, DROP COLUMN source_ref, DROP COLUMN data_source,
            ALTER COLUMN summary SET NOT NULL, ALTER COLUMN era_id SET NOT NULL
    """)
    op.execute("DROP TRIGGER trg_people_updated ON people")
    op.execute("DELETE FROM people WHERE data_source = 'theographic'")
    op.execute("DROP INDEX uq_people_wikidata")
    op.execute("DROP INDEX uq_people_source_ref")
    op.execute("""
        ALTER TABLE people
            DROP CONSTRAINT people_image_credit_check,
            DROP COLUMN updated_at, DROP COLUMN created_at,
            DROP COLUMN image_source_url, DROP COLUMN image_credit, DROP COLUMN image_license,
            DROP COLUMN image_url, DROP COLUMN notes_status, DROP COLUMN verse_count,
            DROP COLUMN dictionary_text, DROP COLUMN source_ref, DROP COLUMN data_source
    """)
