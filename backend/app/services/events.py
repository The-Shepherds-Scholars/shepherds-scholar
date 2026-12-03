"""Events in the Bible, with the statements made about them and the evidence behind each one.

Only published events reach the public site. Events imported from Theographic have no dates on
purpose (see the people_events migration); they are listed in Bible order.
"""

from dataclasses import dataclass, field

from sqlalchemy import Connection, text

from app.services.people import EvidenceArtifact, EvidenceSource, PassageRef, Ref

THEOGRAPHIC_URL = "https://github.com/robertrouse/theographic-bible-metadata"
ROLE_ORDER = "array_position(ARRAY['states','supports','contextualizes','discusses','challenges'], x.evidence_role::text)"


class EventNotFound(Exception):
    pass


@dataclass
class EventSummary:
    slug: str
    title: str
    bible_order: int | None
    first_reference: str | None
    date_label: str | None
    claim_count: int
    data_source: str


@dataclass
class Claim:
    statement: str
    claim_type: str
    rationale: str | None
    sources: list[EvidenceSource] = field(default_factory=list)
    artifacts: list[EvidenceArtifact] = field(default_factory=list)


@dataclass
class EventDetail(EventSummary):
    summary: str | None = None
    date_confidence: str = "undetermined"
    source_url: str | None = None
    passages: list[PassageRef] = field(default_factory=list)
    people: list[Ref] = field(default_factory=list)
    places: list[Ref] = field(default_factory=list)
    claims: list[Claim] = field(default_factory=list)


LIST_SQL = """
SELECT e.*, fp.canonical_reference AS first_reference,
       coalesce(e.date_label, format_year_range(e.earliest_year, e.latest_year)) AS label,
       (SELECT count(*) FROM claims c WHERE c.event_id = e.id) AS claim_count
FROM events e
LEFT JOIN LATERAL (
    SELECT sp.canonical_reference FROM event_passages ep
    JOIN scripture_passages sp ON sp.id = ep.passage_id
    WHERE ep.event_id = e.id ORDER BY ep.sort_order LIMIT 1
) fp ON TRUE
WHERE e.status = 'published'
"""


def _summary(r) -> dict:
    return dict(slug=r.slug, title=r.title, bible_order=r.bible_order, first_reference=r.first_reference,
                date_label=r.label, claim_count=r.claim_count, data_source=r.data_source)


def list_events(conn: Connection) -> list[EventSummary]:
    rows = conn.execute(text(LIST_SQL + " ORDER BY e.bible_order NULLS LAST, e.timeline_order NULLS LAST, e.title"))
    return [EventSummary(**_summary(r)) for r in rows]


def get_event(conn: Connection, slug: str) -> EventDetail:
    r = conn.execute(text(LIST_SQL + " AND e.slug = :slug"), {"slug": slug}).first()
    if r is None:
        raise EventNotFound(slug)
    e = EventDetail(**_summary(r), summary=r.summary, date_confidence=r.date_confidence,
                    source_url=THEOGRAPHIC_URL if r.data_source == "theographic" else None)
    e.passages = [PassageRef(x.id, x.canonical_reference) for x in conn.execute(text("""
        SELECT sp.id, sp.canonical_reference FROM event_passages ep
        JOIN scripture_passages sp ON sp.id = ep.passage_id
        WHERE ep.event_id = :id ORDER BY ep.sort_order"""), {"id": r.id})]
    e.people = [Ref(x.slug, x.name) for x in conn.execute(text("""
        SELECT p.slug, p.name FROM event_people ep JOIN people p ON p.id = ep.person_id
        WHERE ep.event_id = :id ORDER BY p.verse_count DESC, p.name"""), {"id": r.id})]
    e.places = [Ref(x.slug, x.name) for x in conn.execute(text("""
        SELECT p.slug, p.name FROM event_places ep JOIN places p ON p.id = ep.place_id
        WHERE ep.event_id = :id ORDER BY ep.stop_order NULLS LAST, p.name"""), {"id": r.id})]
    for c in conn.execute(text("SELECT * FROM claims WHERE event_id = :id ORDER BY sort_order, statement"), {"id": r.id}):
        claim = Claim(c.statement, c.claim_type, c.rationale)
        claim.sources = [EvidenceSource(**x._mapping) for x in conn.execute(text(f"""
            SELECT s.title, s.author, s.original_date_label, s.url, s.license, x.evidence_role, x.locator, x.annotation
            FROM claim_sources x JOIN sources s ON s.id = x.source_id
            WHERE x.claim_id = :id ORDER BY {ROLE_ORDER}, s.title"""), {"id": c.id})]
        claim.artifacts = [EvidenceArtifact(**x._mapping) for x in conn.execute(text(f"""
            SELECT a.slug, a.name, coalesce(a.date_label, format_year_range(a.earliest_year, a.latest_year)) AS date_label,
                   a.authenticity, a.image_url, a.image_license, a.image_credit, a.image_source_url,
                   x.evidence_role, x.annotation
            FROM claim_artifacts x JOIN artifacts a ON a.id = x.artifact_id
            WHERE x.claim_id = :id ORDER BY {ROLE_ORDER}, a.name"""), {"id": c.id})]
        e.claims.append(claim)
    return e
