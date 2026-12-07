import json
from datetime import date
from pathlib import Path

import httpx
from sqlalchemy import text

from app.core.config import get_settings
from app.jobs import fetch_daily_readings, refresh_passage_cache
from app.services import readings
from app.services.api_bible import ApiBibleClient, api_bible_path
from app.services.versification import Ref
from tests.conftest import add_passage


def _event_with_passage(conn, pid):
    era = conn.execute(text("INSERT INTO eras (slug, name, sort_order) VALUES ('e', 'E', 1) RETURNING id")).scalar_one()
    ev = conn.execute(text("""INSERT INTO events (era_id, slug, title, summary)
                              VALUES (:e, 'ev', 'Ev', 'S') RETURNING id"""), {"e": era}).scalar_one()
    conn.execute(text("INSERT INTO event_passages (event_id, passage_id) VALUES (:e, :p)"), {"e": ev, "p": pid})


def _client(conn, calls):
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        assert request.headers["api-key"] == "test-key"
        return httpx.Response(200, json={
            "data": {"reference": "John 3:16", "content": "  For God so loved...  ", "copyright": "(c) Pub"},
            "meta": {"fumsToken": "tok-xyz"}})
    http = httpx.Client(base_url="https://rest.api.bible/v1", headers={"api-key": "test-key"},
                        transport=httpx.MockTransport(handler))
    return ApiBibleClient(conn, http=http)


def _add_api_translation(conn):
    conn.execute(text("""INSERT INTO bible_translations (code, name, source, api_bible_id, versification, license,
                                                         citation, citation_short)
                         VALUES ('RSVCE', 'Test API Bible', 'api_bible', 'abc-01', 'hebrew', 'Licensed',
                                 'Full test citation', 'TEST © 2000')"""))


def test_paths():
    assert api_bible_path("b", Ref("JHN", 3, 16, 3, 16)) == "/bibles/b/verses/JHN.3.16"
    assert api_bible_path("b", Ref("JHN", 3, 16, 3, 18)) == "/bibles/b/passages/JHN.3.16-JHN.3.18"
    assert api_bible_path("b", Ref("GEN", 12, None, 12, None)) == "/bibles/b/chapters/GEN.12"
    # The NLT Catholic Edition files Daniel and Esther as Greek Daniel and Greek Esther.
    nltce = "b907c8622b59a1f7-01"
    assert api_bible_path(nltce, Ref("DAN", 13, None, 13, None)) == f"/bibles/{nltce}/chapters/DAG.13"
    assert api_bible_path(nltce, Ref("EST", 4, 14, 4, 14)) == f"/bibles/{nltce}/verses/ESG.4.14"


def test_refresh_fetches_once_and_logs(conn):
    _add_api_translation(conn)
    pid = add_passage(conn, "JHN", 3, 16, label="John 3:16")
    _event_with_passage(conn, pid)
    calls = []
    client = _client(conn, calls)

    r1 = refresh_passage_cache.refresh(conn, client)
    assert r1.fetched == 1 and calls == ["/v1/bibles/abc-01/verses/JHN.3.16"]
    row = conn.execute(text("SELECT content, fums_token FROM passage_cache")).one()
    assert row == ("For God so loved...", "tok-xyz")
    assert conn.execute(text("SELECT count(*) FROM external_api_calls WHERE succeeded")).scalar_one() == 1

    r2 = refresh_passage_cache.refresh(conn, client)  # still fresh: no call
    assert r2.fetched == 0 and len(calls) == 1


def test_refresh_respects_budget(conn, monkeypatch):
    _add_api_translation(conn)
    pid = add_passage(conn, "JHN", 3, 16, label="John 3:16")
    _event_with_passage(conn, pid)
    monkeypatch.setattr(get_settings(), "api_bible_monthly_budget", 0)
    calls = []
    report = refresh_passage_cache.refresh(conn, _client(conn, calls))
    assert report.stopped_for_budget and calls == []


def test_refresh_purges_rows_past_30_days(conn):
    _add_api_translation(conn)
    pid = add_passage(conn, "JHN", 3, 16, label="John 3:16")  # not linked: purge only
    conn.execute(text("""INSERT INTO passage_cache (passage_id, translation_code, content, copyright, fetched_at)
                         VALUES (:p, 'RSVCE', 'x', '(c)', now() - interval '31 days')"""), {"p": pid})
    report = refresh_passage_cache.refresh(conn, _client(conn, []))
    assert report.purged == 1


class FakeProvider:
    name = "fake"

    def __init__(self):
        self.calls = []

    def source_url(self, day):
        return f"https://example.org/{day}"

    def fetch(self, day):
        self.calls.append(day)
        return readings.DayReadings(day, "default", "Thursday of the Thirtieth Week", self.source_url(day),
                                    [readings.ReadingRef("First Reading", "Romans 8:31b-39"),
                                     readings.ReadingRef("Gospel", "Luke 13:31-35")], self.name)


def test_readings_fetched_once_per_date(conn):
    p = FakeProvider()
    today = date(2026, 10, 29)
    r1 = fetch_daily_readings.run(conn, p, today)
    assert len(r1.fetched) == get_settings().readings_days_ahead + 1
    r2 = fetch_daily_readings.run(conn, p, today)
    assert r2.fetched == [] and len(p.calls) == len(r1.fetched)

    stored = readings.get_for_date(conn, today)[0]
    assert [r.reference for r in stored.readings] == ["Romans 8:31b-39", "Luke 13:31-35"]
    raw = conn.execute(text("SELECT readings FROM daily_readings WHERE reading_date = :d"), {"d": today}).scalar_one()
    assert all(set(x) == {"section", "reference"} for x in raw)  # references only, no text


class GospelMissingProvider(FakeProvider):
    def fetch(self, day):
        self.calls.append(day)
        return readings.DayReadings(day, "default", "A day", self.source_url(day),
                                    [readings.ReadingRef("First Reading", "Revelation 14:14-19")], self.name)


def test_days_without_a_gospel_are_not_saved(conn):
    today = date(2026, 11, 24)
    report = fetch_daily_readings.run(conn, GospelMissingProvider(), today)
    assert report.fetched == []
    assert len(report.failed) == get_settings().readings_days_ahead + 1
    assert "no Gospel" in report.failed[0]
    assert readings.get_for_date(conn, today) == []


def test_a_stored_day_without_a_gospel_is_fetched_again_and_replaced(conn):
    # Thanksgiving 2026 was stored with no readings before the Gospel check existed.
    today = date(2026, 11, 26)
    readings.save(conn, readings.DayReadings(today, "default", "Thanksgiving", "https://example.org", [], "fake"))
    p = FakeProvider()
    report = fetch_daily_readings.run(conn, p, today)
    assert today in report.fetched
    stored = readings.get_for_date(conn, today)
    assert len(stored) == 1 and [r.section for r in stored[0].readings] == ["First Reading", "Gospel"]


def test_from_fills_in_past_days(conn):
    today = date(2026, 11, 25)
    p = FakeProvider()
    report = fetch_daily_readings.run(conn, p, today, start=date(2026, 11, 23))
    assert report.fetched[:3] == [date(2026, 11, 23), date(2026, 11, 24), today]
    assert len(report.fetched) == 2 + get_settings().readings_days_ahead + 1


def test_refresh_skips_books_the_translation_lacks(conn):
    conn.execute(text("""INSERT INTO bible_translations (code, name, source, api_bible_id, versification, license,
                                                         includes_deuterocanon, citation, citation_short)
                         VALUES ('PROT', 'Test 66-book Bible', 'api_bible', 'p-01', 'hebrew', 'Licensed', FALSE,
                                 'Full test citation', 'TEST © 2000')"""))
    tob = add_passage(conn, "TOB", 12, 15, label="Tobit 12:15")
    jhn = add_passage(conn, "JHN", 3, 16, label="John 3:16")
    _event_with_passage(conn, tob)
    conn.execute(text("INSERT INTO event_passages (event_id, passage_id) SELECT event_id, :p FROM event_passages LIMIT 1"),
                 {"p": jhn})
    calls = []
    report = refresh_passage_cache.refresh(conn, _client(conn, calls))
    assert report.fetched == 1 and calls == ["/v1/bibles/p-01/verses/JHN.3.16"]


def test_usccb_new_layout_reads_every_section():
    # USCCB's November 2026 layout: all readings in one block. No second reading on a weekday.
    html = (Path(__file__).parent / "fixtures" / "usccb_2026-11-24.html").read_text()
    day = readings.parse_usccb_page(html, date(2026, 11, 24), "https://bible.usccb.org/bible/readings/112426.cfm")
    assert day.title == "Memorial of Saint Andrew Dung-Lac, Priest, and Companions, Martyrs"
    assert [(r.section, r.reference) for r in day.readings] == [
        ("First Reading", "Revelation 14:14-19"),
        ("Responsorial Psalm", "Psalms 96:10, 11-12, 13"),
        ("Alleluia", "Revelation 2:10c"),
        ("Gospel", "Luke 21:5-11"),
    ]


def _soup(name):
    from bs4 import BeautifulSoup
    return BeautifulSoup((Path(__file__).parent / "fixtures" / name).read_text(), "html5lib")


def test_usccb_menu_page_lists_each_set_of_readings():
    # Thanksgiving 2026: the day's page only links to the weekday and Thanksgiving Day readings.
    assert readings.menu_links(_soup("usccb_2026-11-26_menu.html")) == [
        "https://bible.usccb.org/bible/readings/112626-Ordinary",
        "https://bible.usccb.org/bible/readings/112626-Thanksgiving",
    ]
    assert readings.mass_type_from_url("https://bible.usccb.org/bible/readings/112626-Thanksgiving") == "thanksgiving"
    # Normal pages are not menus, even when they link to the day's other pages.
    assert readings.menu_links(_soup("usccb_2026-11-26_ordinary.html")) == []
    assert readings.menu_links(_soup("usccb_2026-11-24.html")) == []


def test_usccb_linked_page_reads_like_any_other_day():
    html = (Path(__file__).parent / "fixtures" / "usccb_2026-11-26_ordinary.html").read_text()
    day = readings.parse_usccb_page(html, date(2026, 11, 26), "https://bible.usccb.org/bible/readings/112626-Ordinary")
    assert [r.section for r in day.readings] == ["First Reading", "Responsorial Psalm", "Alleluia", "Gospel"]
    assert day.readings[-1].reference == "Luke 21:20-28"


class TwoMassProvider(FakeProvider):
    def fetch(self, day):
        self.calls.append(day)
        return [
            readings.DayReadings(day, kind, title, self.source_url(day),
                                 [readings.ReadingRef("First Reading", "Revelation 18:1-2"),
                                  readings.ReadingRef("Gospel", gospel)], self.name)
            for kind, title, gospel in [("ordinary", "Thursday", "Luke 21:20-28"),
                                        ("thanksgiving", "Thanksgiving Day", "Luke 17:11-19")]
        ]


def test_a_day_with_two_sets_replaces_the_empty_row(conn):
    today = date(2026, 11, 26)
    readings.save(conn, readings.DayReadings(today, "default", "Thanksgiving", "https://example.org", [], "fake"))
    report = fetch_daily_readings.run(conn, TwoMassProvider(), today)
    assert today in report.fetched
    assert [m.mass_type for m in readings.get_for_date(conn, today)] == ["ordinary", "thanksgiving"]
