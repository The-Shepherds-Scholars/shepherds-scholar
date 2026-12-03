"""The 73 books of the Catholic Bible as pages: what each book is, its chapters (which open in the
Douay-Rheims), and the people and events in it."""

from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import Connection, text

from app.services.people import Ref

PEOPLE_SHOWN = 40


class BookNotFound(Exception):
    pass


@dataclass
class BookSummary:
    slug: str
    code: str
    name: str
    other_names: list[str]
    testament: str
    canon_status: str
    description: str | None
    chapter_count: int


@dataclass
class Chapter:
    number: int
    passage_id: UUID


@dataclass
class BookDetail(BookSummary):
    has_greek_additions: bool = False
    original_language: str | None = None
    language_note: str | None = None
    notes_status: str = "draft"
    chapters: list[Chapter] = field(default_factory=list)
    people: list[Ref] = field(default_factory=list)  # the most-named people, up to PEOPLE_SHOWN
    people_total: int = 0
    events: list[Ref] = field(default_factory=list)


# Whole-chapter passages, stored by scripts.seed_books.
CHAPTERS_SQL = """
SELECT id, book_code, chapter_start FROM scripture_passages
WHERE versification = 'hebrew' AND verse_start IS NULL AND chapter_end IS NULL
"""


def _summary(r, chapters: int) -> dict:
    return dict(slug=r.slug, code=r.code, name=r.name, other_names=list(r.other_names or []),
                testament=r.testament, canon_status=r.canon_status, description=r.description,
                chapter_count=chapters)


def list_books(conn: Connection) -> list[BookSummary]:
    counts: dict[str, int] = {}
    for r in conn.execute(text(CHAPTERS_SQL)):
        counts[r.book_code] = counts.get(r.book_code, 0) + 1
    return [BookSummary(**_summary(r, counts.get(r.code, 0)))
            for r in conn.execute(text("SELECT * FROM canon_books ORDER BY sort_order"))]


def get_book(conn: Connection, slug: str) -> BookDetail:
    r = conn.execute(text("SELECT * FROM canon_books WHERE slug = :s"), {"s": slug}).first()
    if r is None:
        raise BookNotFound(slug)
    chapters = sorted((x.chapter_start, x.id) for x in conn.execute(
        text(CHAPTERS_SQL + " AND book_code = :c"), {"c": r.code}))
    b = BookDetail(**_summary(r, len(chapters)), has_greek_additions=r.has_greek_additions,
                   original_language=r.original_language, language_note=r.language_note,
                   notes_status=r.notes_status, chapters=[Chapter(n, i) for n, i in chapters])
    people = conn.execute(text("""
        SELECT p.slug, p.name, p.verse_count FROM people p
        WHERE EXISTS (SELECT 1 FROM person_passages pp JOIN scripture_passages sp ON sp.id = pp.passage_id
                      WHERE pp.person_id = p.id AND sp.book_code = :c)
        ORDER BY p.verse_count DESC, p.name
    """), {"c": r.code}).all()
    b.people_total = len(people)
    b.people = [Ref(x.slug, x.name) for x in people[:PEOPLE_SHOWN]]
    b.events = [Ref(x.slug, x.title) for x in conn.execute(text("""
        SELECT e.slug, e.title FROM events e
        WHERE e.status = 'published' AND EXISTS (
            SELECT 1 FROM event_passages ep JOIN scripture_passages sp ON sp.id = ep.passage_id
            WHERE ep.event_id = e.id AND sp.book_code = :c)
        ORDER BY e.bible_order NULLS LAST, e.title
    """), {"c": r.code})]
    return b
