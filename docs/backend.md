# Backend (`backend/`) and Docker

The API: a FastAPI app in Python. It reads from PostgreSQL (Neon) and returns JSON to the website.
Render runs it in Docker. Two daily jobs fill the database with data from outside services.

**Run it locally** (from `backend/`):

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
cp .env.example .env               # then fill in NEON_DATABASE_URL or use Docker
.venv/bin/alembic upgrade head     # create or update the tables
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Interactive API docs: http://localhost:8000/docs

## Design rules

- **Visitors never wait on outside APIs.** Page requests only read the database. Jobs fetch
  API.Bible and USCCB data ahead of time.
- **Scripture is stored as references.** Text comes from the local Douay-Rheims or the API.Bible
  cache when a page asks for it, so translation licensing is handled in one place.
- **Copyrighted text is handled carefully.** Daily readings store references and a link, never the
  reading text. API.Bible text is cached for at most 30 days, with its copyright line, as API.Bible
  requires.
- **Plain SQL.** Queries are written as SQL through SQLAlchemy, not hidden behind an ORM.
- **Data that only changes on import is served as static files.** Places and artifacts are
  exported weekly to `frontend/public/data/` and served by Cloudflare, so the map never waits for
  Render to wake up. The `/places` and `/artifacts` endpoints return the same JSON and are what the
  site falls back to (for example in local development before an export).

## Endpoints

| Method and path | Returns | File |
|---|---|---|
| `GET /api/v1/health` | `{"status": "ok"}`, without touching the database | `app/main.py` |
| `GET /api/v1/translations` | Enabled Bible translations (DRC first) | `app/routers/scripture.py` |
| `GET /api/v1/passages/{id}?translation=NLT` | One passage's text in the requested translation, or the Douay-Rheims with a note | `app/routers/scripture.py` |
| `GET /api/v1/places?featured=true` | Places for the map, in chip order (`featured` = only the chips) | `app/routers/places.py` |
| `GET /api/v1/places/{slug}` | One place: names, location confidence, draft status, candidate sites, Scripture passages, published events | `app/routers/places.py` |
| `GET /api/v1/artifacts` | Every artifact: find site and coordinates, dates, museum, photo with license and credit, authenticity, and the claims on published events it bears on. Curated first, then oldest first | `app/routers/artifacts.py` |
| `POST /api/v1/analytics` | Adds page views and clicks to daily totals. Accepts JSON sent as text/plain (from `sendBeacon`), up to 50 events | `app/routers/analytics.py` |
| `GET /api/v1/readings/today` | Today's Mass reading references and the USCCB link | `app/routers/readings.py` |
| `GET /api/v1/readings/{YYYY-MM-DD}` | The same for any date | `app/routers/readings.py` |

## `app/`: the API

| File | What it does | Why |
|---|---|---|
| `main.py` | Creates the FastAPI app, adds CORS (which websites may call it), registers the routers, defines `/health` | The entry point Uvicorn runs |
| `core/config.py` | All settings, read from environment variables or `.env`. If `NEON_DATABASE_URL` is set it replaces `DATABASE_URL`, adding the `+psycopg` driver prefix | One typed place for configuration. Neon connection strings can be pasted exactly as Neon gives them |
| `core/database.py` | Creates the database connection pool, and `get_conn()`, which gives each request its own transaction | A failed request never leaves half-written data |
| `routers/scripture.py` | The `/translations` and `/passages` endpoints and their response shapes | Routers only handle HTTP; the logic lives in `services/` |
| `routers/readings.py` | The `/readings` endpoints | Same split |
| `services/scripture.py` | Finds a passage's text: Douay-Rheims from `local_verses`, or API.Bible text from `passage_cache` if under 30 days old, otherwise falls back to the Douay-Rheims and says why | The core reading logic, in one place and tested |
| `services/versification.py` | Converts Psalm numbers between Hebrew numbering (most modern Bibles) and Greek/Latin numbering (the Douay-Rheims) | Psalm 23 in the NLT is Psalm 22 in the Douay-Rheims |
| `services/api_bible.py` | Small API.Bible client. Logs every call, and stops when the monthly budget is used up | Used only by the job, so API.Bible costs never depend on traffic |
| `services/places.py` | Lists places and builds a place's detail; passage labels are built from the book name like every other passage | One place for the map's data rules |
| `routers/artifacts.py` | The `/artifacts` endpoint and its response shape | Same split. The static export reuses these shapes, so the files and the API always match |
| `services/artifacts.py` | Lists every artifact with its place, its location (the find spot, else the place's), a date label, and its claims on published events | One query for the whole list; it's small enough to send in one file |
| `services/readings.py` | Saves and loads daily readings; the USCCB provider that fetches them | Stores references only, since the lectionary text is copyrighted |

## Daily jobs

They run once a day in GitHub Actions (`.github/workflows/daily-readings.yml`, 10:00 UTC), or by hand
with `python -m …` from `backend/`.

| File | What it does | Why |
|---|---|---|
| `app/jobs/fetch_daily_readings.py` | Fetches readings for today and the next 6 days, skipping dates already stored. Reads USCCB's November 2026 page layout (every reading in one block) itself, keeping only names and references. On days with more than one set of readings (Thanksgiving, Christmas, Easter), the day's page is a menu of links; the job follows each link and saves each set under its own `mass_type`, such as `ordinary` and `thanksgiving`. Saves a day only if it has a Gospel, treats a stored day without one as missing (so the next run replaces it), and exits with an error if any day failed. `--from YYYY-MM-DD` also fills in past days; the Daily jobs workflow's **Run workflow** button has a box for it | A missed day catches up on the next run. USCCB sometimes asks for a browser check, so the workflow installs a headless browser. A day missing its Gospel means the page wasn't read properly; saving it would lock in the gap, since stored dates are never fetched again. Failing the run makes problems show up red on the Actions tab instead of passing quietly |
| `app/jobs/refresh_passage_cache.py` | Deletes cached API.Bible text over 30 days old, then fetches passages that are missing or over 25 days old, until the monthly budget runs out. Skips deuterocanonical books for translations that lack them, and the thousands of verses linked to imported places | Follows API.Bible's 30-day rule, and refreshes before the deadline |

The workflow needs the GitHub secret `NEON_DATABASE_URL`. The API.Bible step needs `API_BIBLE_KEY`,
and skips itself without it.

## Weekly data

The **Weekly data** workflow (`.github/workflows/weekly-data.yml`) runs on Mondays at 11:00 UTC, or
from the Actions tab with "Run workflow". It:

1. Stops with a clear error if Neon isn't on the latest migration. It never migrates by itself.
2. Runs `scripts/import_wikidata_artifacts.py`. If Wikidata is down, the run carries on.
3. Runs `scripts/export_static_data.py`, which writes `frontend/public/data/`.
4. Commits those files as `github-actions[bot]` if anything changed, which makes Cloudflare rebuild
   the site. The export has no timestamps, so a week with no changes makes no commit.

It needs the `NEON_DATABASE_URL` secret, and permission to push to `main`. If `main` is ever
protected, allow `github-actions[bot]` to push or the commit step will fail.

To apply migrations without your own computer, run the **Migrate database** workflow
(`.github/workflows/migrate.yml`) from the Actions tab. It runs `alembic upgrade head` against Neon,
then `scripts.seed_artifacts`. Use it when your network blocks Neon's database port (5432); many
school and office networks do, and the connection then hangs or is refused.

Render also redeploys on each of these commits even though only website files changed. That is
harmless, but you can stop it in Render under Settings > Build Filters by including only
`backend/**`.

## `scripts/`

| File | What it does | Why |
|---|---|---|
| `import_openbible_places.py` | Imports every place from OpenBible.info's Bible Geocoding Data (CC BY 4.0): coordinates, confidence from OpenBible's scores, competing sites, and verse links. Safe to re-run; never touches curated places | See the script's docstring for the download commands and how OpenBible's scores map to Certain/Probable/Possible |
| `analytics_report.py` | Prints the most-visited pages and most-clicked items: `python -m scripts.analytics_report --days 7`, or `--page /map` for one page | Read-only |
| `seed_places.py` | Loads the map's featured places (Jerusalem, Bethlehem, Nazareth, Capernaum, Emmaus) with candidates and passages. Safe to re-run. Notes are drafts written with AI help, stored as `notes_status = 'draft'` | Content kept out of migrations so it can be edited and re-run. Run `python -m scripts.seed_places` after migrating |
| `seed_artifacts.py` | Loads 9 hand-picked artifacts: the Pilate Stone, the Caiaphas ossuary, the Temple Warning inscription, the Magdala Stone, the Capernaum synagogue, the Siloam inscription, and the James ossuary (marked `debated`), plus two from the faith’s later spread (context `spread`, with their own find coordinates): the Nestorian Stele in China and the St. Thomas Mount cross in India. Safe to re-run. Descriptions are drafts written with AI help (`notes_status = 'draft'`) | Run after `seed_places` and the OpenBible import, so find sites like Caesarea and Magdala exist. Photos come from the Wikidata import, not this file |
| `import_wikidata_artifacts.py` | For every place with a Wikidata id inside `REGION` (the Holy Land and its neighbors: Israel, the Palestinian territories, western Jordan, southern Lebanon and Syria, northern Sinai), imports items whose "location of discovery" is that place and whose date falls between 3001 BCE and 700 CE. Skips items with no English name. Imports are marked `unreviewed`, and the map hides them unless a visitor asks to see them. Also fills curated artifacts' empty photo, museum, find spot, and year found, and gets each photo's license and author from Wikimedia Commons | Run weekly by the Weekly data workflow. `REGION` keeps out places like Egypt, Susa, and Rome, where Wikidata lists over a thousand museum objects that say nothing about the Bible; to cover more ground, widen `REGION`. Never overwrites curated text. Fetches everything before writing, so Neon isn't kept awake while waiting on Wikidata |
| `export_static_data.py` | Writes `places.json`, `places/<slug>.json`, and `artifacts.json` to `frontend/public/data/` (or a folder you name), using the same response shapes as the API | Lets Cloudflare serve the map's data, so visitors never wait for Render or use Neon's free hours |
| `import_douay_rheims.py` | Loads the Douay-Rheims from `data/DRC.json` into `local_verses`. Safe to re-run. Skips books outside the 73-book Catholic canon | The default translation is stored locally, so it costs nothing to serve and needs no API |

## `alembic/`: database migrations

Each migration is one versioned change to the database. Run `alembic upgrade head` to apply any that
are new. The tables themselves are explained in [database.md](database.md).

| File | What it does |
|---|---|
| `alembic.ini` | Alembic settings. The database address comes from the app's settings, not this file |
| `alembic/env.py` | Connects Alembic to the database using the app's settings |
| `alembic/script.py.mako` | Template for new migration files |
| `versions/core_content_schema.py` | The 73 books, eras, events, people, places, claims, sources, passages, pathways |
| `versions/scripture_text_cache.py` | Translations, Douay-Rheims verses, the API.Bible cache, daily readings, the API call log |
| `versions/book_language_info.py` | Each book's original language, and what each translation was made from |
| `versions/api_bible_nlt_gnt.py` | Adds the NLT and GNT from API.Bible, and whether each translation includes the deuterocanonical books |
| `versions/analytics_daily.py` | Daily visit and click totals, with no personal data |
| `versions/place_sources.py` | Marks each place as curated or imported from OpenBible.info, with OpenBible's id and page link |
| `versions/place_candidates_passages.py` | Places' common name, draft status, and chip order; candidate sites; Scripture passages per place |
| `versions/api_bible_citations.py` | The full and short API.Bible citation for each translation, required for API.Bible translations |
| `versions/artifacts.py` | Artifacts (finds, with authenticity, dates, photos and their licenses) and `claim_artifacts`, plus the rule that only accepted artifacts can support a claim |
| `versions/artifact_context.py` | Each artifact’s context: `biblical`, or `spread` for the faith’s later spread. Extends the rule so only accepted, biblical artifacts can support a claim |

## `tests/`

Run with `.venv/bin/pytest -q`. **The tests delete everything in the database they use**, so they
force `NEON_DATABASE_URL` empty and use `TEST_DATABASE_URL`, which defaults to a local Docker test
database. To test against Neon, create a throwaway Neon branch and point `TEST_DATABASE_URL` at it;
never use the main branch.

| File | What it checks |
|---|---|
| `conftest.py` | Setup: wipes the test database, runs every migration, and turns off the real API.Bible translations. Each test runs in a transaction that is rolled back afterwards |
| `test_api.py` | The endpoints answer correctly over HTTP |
| `test_scripture.py` | Passage lookup, Psalm numbering, the API.Bible cache, the 30-day limit, fallback notes |
| `test_versification.py` | Psalm number conversion, including merged and split psalms |
| `test_jobs.py` | Both daily jobs, using fake API.Bible and USCCB responses |
| `test_openbible_import.py` | The OpenBible import: curated places kept, no duplicates, names, candidates, Psalm numbering, and that the API.Bible job skips imported verses |
| `test_analytics.py` | Visit and click counting, daily totals, and rejecting bad or oversized input |
| `test_places.py` | The places seed (repeatable), place details, and the `/places` endpoints |
| `test_artifacts.py` | The artifacts seed; that a debated artifact can't support a claim; that photos need a license; Wikidata date and photo parsing; that the import never overwrites curated text; and that the static export matches the API exactly. Uses fake Wikidata and Commons responses, never the network |
| `test_import.py` | A full Douay-Rheims import. Skipped unless `data/DRC.json` exists |

## Other files

| File | What it does | Why |
|---|---|---|
| `pyproject.toml` | The package's dependencies; `pip install -e ".[dev]"` installs them plus pytest | One list for Docker, GitHub Actions, and your computer |
| `.env` (not in git) | Your local settings and secrets | Never committed |
| `.env.example` | Every setting, no secrets | Copy to `.env` on first setup |
| `data/` | Holds the downloaded `DRC.json` (about 10 MB); its `.gitignore` keeps it out of git | Too big for the repo, and easy to download again |

## Docker

| File | What it does | Why |
|---|---|---|
| `backend/Dockerfile` | Builds the API image: Python 3.12 slim, installs the package, copies the code and migrations, then runs Uvicorn on `$PORT` | Render builds this on every push to `main`. `$PORT` lets the host choose the port. `exec` makes Uvicorn shut down cleanly when the host stops it |
| `backend/.dockerignore` | Leaves `.venv`, `.env`, `data/`, tests, and caches out of the image | Smaller image, and no secrets inside it |
| `docker-compose.yml` (repo root) | Runs PostgreSQL 16 locally on port 5432 (user and password `postgres`, database `shepherds_scholar`), keeping data in a named volume | A local database for offline work and for tests, separate from Neon. Start with `docker compose up -d` |

Docker Desktop is only needed for the local database. The API runs fine on your computer without it,
connected to Neon.

## Hosting on Render

Web service `shepherds-scholar`, free plan, Docker, root directory `backend`, Ohio region. It
redeploys on every push to `main`. Environment variables: `NEON_DATABASE_URL`, `CORS_ORIGINS` (a
JSON list that includes the Cloudflare site's address), `API_BIBLE_KEY`. Cloudflare preview builds
get a new address each time, like `708800b9-shepherds-scholar.gjr6906.workers.dev`; the API allows
those by default through `cors_origin_regex` in `app/core/config.py`, so they never need adding to
`CORS_ORIGINS`. `tests/test_cors.py` checks that look-alike addresses are still refused. The free plan sleeps after
about 15 idle minutes, so the first request after that takes 30 to 60 seconds.
