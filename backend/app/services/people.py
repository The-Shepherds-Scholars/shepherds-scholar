"""People named in the Bible, and the evidence for them from outside it.

Most people come from Theographic Bible Metadata (CC BY-SA 4.0); a hand-picked few also have a
short description, an artwork, and evidence: finds (person_artifacts) and ancient writers
(person_sources). The static export writes the list and each person's details to files.
"""

from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import Connection, text

KNOWN_FOR_CHARS = 100
THEOGRAPHIC_PERSON_URL = "https://theographic.netlify.app/person/{ref}"
NEW_ADVENT_URL = "https://www.newadvent.org/cathen/{id}.htm"  # the Catholic Encyclopedia (1913) online


class PersonNotFound(Exception):
    pass


@dataclass
class PersonSummary:
    slug: str
    name: str
    alternate_names: list[str]
    known_for: str | None  # a short line to tell people with the same name apart
    verse_count: int
    first_reference: str | None
    attested_outside_scripture: str
    evidence_count: int
    data_source: str


@dataclass
class EvidenceArtifact:
    slug: str
    name: str
    date_label: str | None
    authenticity: str
    image_url: str | None
    image_license: str | None
    image_credit: str | None
    image_source_url: str | None
    evidence_role: str
    annotation: str | None


@dataclass
class EvidenceSource:
    title: str
    author: str | None
    original_date_label: str | None
    url: str | None
    license: str | None
    evidence_role: str
    locator: str | None
    annotation: str | None


@dataclass
class PassageRef:
    id: UUID
    reference: str


@dataclass
class Ref:
    slug: str
    title: str


@dataclass
class PersonDetail(PersonSummary):
    description: str | None = None
    notes_status: str = "draft"
    catholic_encyclopedia_url: str | None = None  # the person's article (1913), at New Advent
    wikidata_id: str | None = None
    image_url: str | None = None
    image_license: str | None = None
    image_credit: str | None = None
    image_source_url: str | None = None
    source_url: str | None = None
    passages: list[PassageRef] = field(default_factory=list)
    events: list[Ref] = field(default_factory=list)
    artifacts: list[EvidenceArtifact] = field(default_factory=list)
    sources: list[EvidenceSource] = field(default_factory=list)


def known_for(description: str | None, imported: str | None) -> str | None:
    """The first sentence of the hand-written description, or else the line the import built from
    family links ("Son of Ahaz"), cut to a short line."""
    s = (description or imported or "").strip().split("\n", 1)[0]
    if not s:
        return None
    end = s.find(". ")
    if 0 < end < KNOWN_FOR_CHARS:
        return s[:end + 1]
    if len(s) <= KNOWN_FOR_CHARS:
        return s
    return s[:KNOWN_FOR_CHARS].rsplit(" ", 1)[0].rstrip(",;:") + "…"


LIST_SQL = """
SELECT p.*, fp.canonical_reference AS first_reference,
       (SELECT count(*) FROM person_artifacts x WHERE x.person_id = p.id)
     + (SELECT count(*) FROM person_sources x WHERE x.person_id = p.id) AS evidence_count
FROM people p
LEFT JOIN LATERAL (
    SELECT sp.canonical_reference FROM person_passages pp
    JOIN scripture_passages sp ON sp.id = pp.passage_id
    WHERE pp.person_id = p.id ORDER BY pp.sort_order LIMIT 1
) fp ON TRUE
"""


def _summary(r) -> dict:
    return dict(
        slug=r.slug, name=r.name, alternate_names=list(r.alternate_names or []),
        known_for=known_for(r.description, r.known_for), verse_count=r.verse_count,
        first_reference=r.first_reference, attested_outside_scripture=r.attested_outside_scripture,
        evidence_count=r.evidence_count, data_source=r.data_source,
    )


def list_people(conn: Connection) -> list[PersonSummary]:
    """Everyone, those with evidence first, then by how often the Bible names them."""
    rows = conn.execute(text(f"SELECT * FROM ({LIST_SQL}) x ORDER BY x.evidence_count = 0, x.verse_count DESC, x.name, x.slug"))
    return [PersonSummary(**_summary(r)) for r in rows]


def get_person(conn: Connection, slug: str) -> PersonDetail:
    r = conn.execute(text(LIST_SQL + " WHERE p.slug = :slug"), {"slug": slug}).first()
    if r is None:
        raise PersonNotFound(slug)
    p = PersonDetail(
        **_summary(r), description=r.description, notes_status=r.notes_status,
        catholic_encyclopedia_url=NEW_ADVENT_URL.format(id=r.catholic_encyclopedia_id) if r.catholic_encyclopedia_id else None,
        wikidata_id=r.wikidata_id, image_url=r.image_url,
        image_license=r.image_license, image_credit=r.image_credit, image_source_url=r.image_source_url,
        source_url=THEOGRAPHIC_PERSON_URL.format(ref=r.source_ref) if r.data_source == "theographic" else None,
    )
    p.passages = [PassageRef(x.id, x.canonical_reference) for x in conn.execute(text("""
        SELECT sp.id, sp.canonical_reference FROM person_passages pp
        JOIN scripture_passages sp ON sp.id = pp.passage_id
        WHERE pp.person_id = :id ORDER BY pp.sort_order"""), {"id": r.id})]
    p.events = [Ref(x.slug, x.title) for x in conn.execute(text("""
        SELECT e.slug, e.title FROM event_people ep JOIN events e ON e.id = ep.event_id
        WHERE ep.person_id = :id AND e.status = 'published'
        ORDER BY e.bible_order NULLS LAST, e.title"""), {"id": r.id})]
    p.artifacts = [EvidenceArtifact(**x._mapping) for x in conn.execute(text("""
        SELECT a.slug, a.name, coalesce(a.date_label, format_year_range(a.earliest_year, a.latest_year)) AS date_label,
               a.authenticity, a.image_url, a.image_license, a.image_credit, a.image_source_url,
               x.evidence_role, x.annotation
        FROM person_artifacts x JOIN artifacts a ON a.id = x.artifact_id
        WHERE x.person_id = :id
        ORDER BY array_position(ARRAY['states','supports','contextualizes','discusses','challenges'], x.evidence_role::text), a.name
    """), {"id": r.id})]
    p.sources = [EvidenceSource(**x._mapping) for x in conn.execute(text("""
        SELECT s.title, s.author, s.original_date_label, s.url, s.license, x.evidence_role, x.locator, x.annotation
        FROM person_sources x JOIN sources s ON s.id = x.source_id
        WHERE x.person_id = :id
        ORDER BY array_position(ARRAY['states','supports','contextualizes','discusses','challenges'], x.evidence_role::text), s.title
    """), {"id": r.id})]
    return p
