import { useDeferredValue, useEffect, useId, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import ScholarDefinition from '../components/ScholarDefinition';
import Skeleton from '../components/Skeleton';
import { BeingChecked, ComingSoon } from '../components/StatusTag';
import { GLOSSARY, type GlossaryEntry, type GlossaryTerm } from '../data/glossary';
import { SITE_PAGES, type SitePage } from '../data/sitePages';
import { ARTIFACT_TYPE, AUTHENTICITY, countByPlace, useArtifacts, type Artifact } from '../lib/artifacts';
import { useBooks, type BookSummary } from '../lib/books';
import { ATTESTED, useEvents, usePeople, type EventSummary, type PersonSummary } from '../lib/people';
import { CONFIDENCE, placeLabel, usePlaces, type PlaceSummary } from '../lib/places';
import { MAX_QUERY, buildIndex, closeMatches, search, type SearchHit, type SearchItem, type SearchKind } from '../lib/search';

// One search box for everything the site already holds: people and events in the Bible, places,
// archaeological finds, glossary terms, and pages. Results come only from the site's own data; when nothing matches, the page
// says so plainly instead of guessing.

type Item =
  | (SearchItem & { kind: 'book'; book: BookSummary })
  | (SearchItem & { kind: 'person'; person: PersonSummary })
  | (SearchItem & { kind: 'event'; event: EventSummary })
  | (SearchItem & { kind: 'place'; place: PlaceSummary })
  | (SearchItem & { kind: 'find'; find: Artifact })
  | (SearchItem & { kind: 'term'; term: GlossaryTerm })
  | (SearchItem & { kind: 'page'; page: SitePage });

const GROUPS: Array<{ kind: SearchKind; heading: string }> = [
  { kind: 'page', heading: 'Pages' },
  { kind: 'book', heading: 'Books of the Bible' },
  { kind: 'person', heading: 'People in the Bible' },
  { kind: 'event', heading: 'Events in the Bible' },
  { kind: 'place', heading: 'Places in the Bible' },
  { kind: 'find', heading: 'Archaeological finds' },
  { kind: 'term', heading: 'Glossary terms' },
];
const FIRST_SHOWN = 8;
// Pages and books get a small head start, so "mass" leads with the guide to Mass and "john" with
// the Gospel of John rather than the many people named John.
const rank = (g: { kind: SearchKind; hits: SearchHit[] }) => g.hits[0].score + (g.kind === 'page' ? 15 : g.kind === 'book' ? 10 : 0);
const NO_PLACES: PlaceSummary[] = [];
const NO_FINDS: Artifact[] = [];
const NO_PEOPLE: PersonSummary[] = [];
const NO_EVENTS: EventSummary[] = [];
const NO_BOOKS: BookSummary[] = [];

export default function Search() {
  // The box keeps its own text and copies it to the address (?q=) after each change. Reading the
  // text back from the address instead drops letters when someone types fast.
  const [params, setParams] = useSearchParams();
  const urlQuery = params.get('q') ?? '';
  const [query, setQuery] = useState(urlQuery);
  const written = useRef(urlQuery);
  useEffect(() => {
    if (query === written.current) return;
    written.current = query;
    setParams(query ? { q: query } : {}, { replace: true });
  }, [query, setParams]);
  useEffect(() => {
    // The address changed from outside the box (Back, or a link to another search).
    if (urlQuery !== written.current) {
      written.current = urlQuery;
      setQuery(urlQuery);
    }
  }, [urlQuery]);
  const inputId = useId();
  const places = usePlaces();
  const artifacts = useArtifacts();
  const allPlaces = places.data ?? NO_PLACES;
  const finds = artifacts.data ?? NO_FINDS;
  const people = usePeople();
  const events = useEvents();
  const everyone = people.data ?? NO_PEOPLE;
  const allEvents = events.data ?? NO_EVENTS;
  const books = useBooks();
  const allBooks = books.data ?? NO_BOOKS;

  const index = useMemo(() => buildIndex<Item>([
    ...SITE_PAGES.map((page): Item => ({
      kind: 'page', id: page.path, title: page.title, aliases: page.keywords, text: [page.description, ...page.keywords], page,
    })),
    ...allBooks.map((book): Item => ({
      kind: 'book', id: book.slug, title: book.name, aliases: [book.code, ...book.other_names],
      text: [book.description ?? ''], book,
    })),
    ...everyone.map((person): Item => ({
      kind: 'person', id: person.slug, title: person.name, aliases: person.alternate_names,
      text: [person.known_for ?? ''], person,
    })),
    ...allEvents.map((event): Item => ({
      kind: 'event', id: event.slug, title: event.title, aliases: [], text: [event.first_reference ?? ''], event,
    })),
    ...allPlaces.map((place): Item => ({
      kind: 'place', id: place.slug, title: placeLabel(place),
      aliases: [place.name, place.ancient_name, place.modern_name ?? ''], text: [place.place_type], place,
    })),
    ...finds.map((find): Item => ({
      kind: 'find', id: find.slug, title: find.name, aliases: [],
      text: [find.place_name ?? '', find.museum ?? '', ARTIFACT_TYPE[find.artifact_type].label, find.significance ?? '', find.description ?? ''],
      find,
    })),
    ...(Object.keys(GLOSSARY) as GlossaryTerm[]).map((term): Item => ({
      kind: 'term', id: term, title: GLOSSARY[term].term, aliases: [], text: [GLOSSARY[term].definition], term,
    })),
  ]), [allBooks, everyone, allEvents, allPlaces, finds]);

  const findCounts = useMemo(() => countByPlace(finds.filter((a) => a.authenticity !== 'unreviewed')), [finds]);
  // Results follow the box a moment behind when the browser is busy, so typing never stutters.
  const deferred = useDeferredValue(query);
  const hits = useMemo(() => search(index, deferred, 200), [index, deferred]);
  const close = useMemo(() => (hits.length === 0 ? closeMatches(index, deferred) : []), [index, deferred, hits.length]);
  const loading = places.isPending || artifacts.isPending || people.isPending || events.isPending || books.isPending;
  const trimmed = deferred.trim().slice(0, MAX_QUERY);
  const failed = [
    books.isError && 'books', people.isError && 'people', events.isError && 'events', places.isError && 'places', artifacts.isError && 'finds',
  ].filter(Boolean) as string[];

  // Groups with the best match first. A page gets a small head start, so a search for "mass"
  // leads with the guide to Mass rather than the glossary entry for the word.
  const groups = useMemo(() => GROUPS
    .map((g) => ({ ...g, hits: hits.filter((h) => h.item.kind === g.kind) }))
    .filter((g) => g.hits.length > 0)
    .sort((a, b) => rank(b) - rank(a)), [hits]);

  return (
    <main>
      <h1>Search</h1>
      <p className="lead">
        Find books, people, events, and places in the Bible, archaeological finds, glossary terms, and pages, all in one box.
      </p>

      <form role="search" onSubmit={(e) => e.preventDefault()} style={{ marginTop: 24, maxWidth: 640 }}>
        <label htmlFor={inputId} style={{ display: 'block', fontWeight: 500, marginBottom: 6 }}>Search the site</label>
        <input
          id={inputId}
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Try Pilate, Hezekiah, Capernaum, or ossuary"
          autoComplete="off"
          maxLength={MAX_QUERY}
          autoFocus
          style={{ width: '100%', minHeight: 48, padding: '0 14px', font: 'inherit', border: '1px solid #8c8580', borderRadius: 8 }}
        />
      </form>

      {failed.length > 0 && (
        <p className="status-note" role="note" style={{ marginTop: 16, maxWidth: '64ch' }}>
          Some results couldn’t be loaded ({failed.join(', ')}), so they’re left out. Try again in a minute.
        </p>
      )}

      <div aria-live="polite" style={{ marginTop: 28 }}>
        {!trimmed ? (
          <Covered />
        ) : loading && hits.length === 0 ? (
          <Skeleton height={120} />
        ) : hits.length > 0 ? (
          <>
            <p className="small-note" style={{ margin: 0 }}>
              {hits.length === 1 ? '1 result' : `${hits.length >= 200 ? 'Over 200' : hits.length} results`} for “{trimmed}”
            </p>
            {groups.map((g) => (
              <Group key={`${g.kind}:${trimmed}`} heading={g.heading} hits={g.hits} findCounts={findCounts} />
            ))}
          </>
        ) : close.length > 0 ? (
          <>
            <p style={{ margin: 0 }}>
              Nothing matches “{trimmed}” exactly. These are spelled almost the same:
            </p>
            <ResultList hits={close} findCounts={findCounts} showKind />
          </>
        ) : (
          <NotFound query={trimmed} />
        )}
      </div>
    </main>
  );
}

function Group({ heading, hits, findCounts }: { heading: string; hits: SearchHit<Item>[]; findCounts: Map<string, number> }) {
  const [showAll, setShowAll] = useState(false);
  const shown = showAll ? hits : hits.slice(0, FIRST_SHOWN);
  return (
    <section style={{ marginTop: 28 }}>
      <h2 style={{ margin: '0 0 10px', fontSize: 24 }}>
        {heading} <span className="small-note" style={{ fontFamily: 'var(--font-body)' }}>({hits.length})</span>
      </h2>
      <ResultList hits={shown} findCounts={findCounts} />
      {hits.length > FIRST_SHOWN && (
        <button type="button" onClick={() => setShowAll(!showAll)} style={{ ...linkButton, marginTop: 10 }}>
          {showAll ? 'Show fewer' : `Show all ${hits.length}`}
        </button>
      )}
    </section>
  );
}

const KIND_LABEL: Record<SearchKind, string> = {
  book: 'Book', person: 'Person', event: 'Event', page: 'Page', place: 'Place', find: 'Find', term: 'Glossary term',
};

function ResultList({ hits, findCounts, showKind = false }: { hits: SearchHit<Item>[]; findCounts: Map<string, number>; showKind?: boolean }) {
  return (
    <ul style={{ listStyle: 'none', margin: '10px 0 0', padding: 0, display: 'grid', gap: 10, maxWidth: 760 }}>
      {hits.map(({ item }) => (
        <li key={`${item.kind}:${item.id}`} className="card" style={{ padding: '14px 18px' }}>
          {showKind && <span className="small-note" style={{ display: 'block' }}>{KIND_LABEL[item.kind]}</span>}
          <Result item={item} findCounts={findCounts} />
        </li>
      ))}
    </ul>
  );
}

function Result({ item, findCounts }: { item: Item; findCounts: Map<string, number> }) {
  switch (item.kind) {
    case 'book': {
      const b = item.book;
      return (
        <>
          <Link to={`/books/${encodeURIComponent(b.slug)}`} style={titleLink}>{b.name}</Link>
          {b.description && <p style={{ ...detail, color: 'inherit' }}>{b.description}</p>}
          <p style={detail}>
            Book of the {b.testament === 'OT' ? 'Old' : 'New'} Testament
            {b.canon_status === 'deuterocanonical' && <> · <ScholarDefinition term="deuterocanonical">deuterocanonical</ScholarDefinition></>}
            {b.other_names.length > 0 && <> · also called {b.other_names.join(', ')}</>}
          </p>
        </>
      );
    }
    case 'person': {
      const p = item.person;
      const attested = ATTESTED[p.attested_outside_scripture];
      return (
        <>
          <Link to={`/people/${encodeURIComponent(p.slug)}`} style={titleLink}>{p.name}</Link>
          {p.known_for && <p style={{ ...detail, color: 'inherit' }}>{p.known_for}</p>}
          <p style={detail}>
            Person in the Bible{p.verse_count > 0 && <> · {p.verse_count === 1 ? '1 verse' : `${p.verse_count} verses`}</>}
            {p.first_reference && <>{p.verse_count > 0 ? ', first in' : ' · in'} {p.first_reference}</>}
            {p.attested_outside_scripture !== 'unassessed' && (
              <> · <ScholarDefinition term={attested.term}>{attested.label}</ScholarDefinition></>
            )}
          </p>
        </>
      );
    }
    case 'event': {
      const e = item.event;
      return (
        <>
          <Link to={`/events/${encodeURIComponent(e.slug)}`} style={titleLink}>{e.title}</Link>
          <p style={detail}>
            Event in the Bible{e.first_reference && <> · {e.first_reference}</>}
            {e.claim_count > 0 && <> · evidence from outside the Bible</>}
          </p>
        </>
      );
    }
    case 'page':
      return (
        <>
          <Link to={item.page.path} style={titleLink}>{item.page.title}</Link>
          {item.page.comingSoon && <> <ComingSoon /></>}
          <p style={detail}>{item.page.description}</p>
        </>
      );
    case 'place': {
      const p = item.place;
      const n = findCounts.get(p.slug) ?? 0;
      return (
        <>
          <Link to={`/map?place=${encodeURIComponent(p.slug)}`} style={titleLink}>{item.title}</Link>
          <p style={detail}>
            Place in the Bible
            {p.ancient_name && p.ancient_name !== p.name && <> · also called {p.ancient_name}</>}
            {' · '}location: <ScholarDefinition term={CONFIDENCE[p.location_confidence].term}>{CONFIDENCE[p.location_confidence].label.toLowerCase()}</ScholarDefinition>
            {p.latitude === null && <> · not on the map</>}
            {n > 0 && <> · {n === 1 ? '1 find' : `${n} finds`}</>}
          </p>
        </>
      );
    }
    case 'find': {
      const a = item.find;
      return (
        <>
          <Link to={`/map?artifact=${encodeURIComponent(a.slug)}`} style={titleLink}>{a.name}</Link>
          {a.authenticity === 'unreviewed' && <> <BeingChecked label="Not yet reviewed" /></>}
          <p style={detail}>
            {a.context === 'spread' ? <ScholarDefinition term="spreadOfFaith">Spread of the faith</ScholarDefinition> : 'Archaeological find'}
            {' · '}<ScholarDefinition term={ARTIFACT_TYPE[a.artifact_type].term}>{ARTIFACT_TYPE[a.artifact_type].label}</ScholarDefinition>
            {a.date_label && <> · {a.date_label}</>}
            {a.place_name && <> · {a.place_name}</>}
            {' · '}<ScholarDefinition term={AUTHENTICITY[a.authenticity].term}>{AUTHENTICITY[a.authenticity].label}</ScholarDefinition>
          </p>
          {a.significance && <p style={{ ...detail, color: 'inherit' }}>{a.significance}</p>}
        </>
      );
    }
    case 'term': {
      const g: GlossaryEntry = GLOSSARY[item.term];
      return (
        <>
          <ScholarDefinition term={item.term}>
            <span style={{ fontSize: 19, fontWeight: 600 }}>{g.term}</span>
          </ScholarDefinition>
          <p style={{ ...detail, color: 'inherit' }}>{g.definition}</p>
          {g.url && (
            <p style={detail}>
              <a href={g.url} target="_blank" rel="noreferrer">{g.sourceLabel ?? 'Learn more'}</a>
            </p>
          )}
        </>
      );
    }
  }
}

/** Shown when nothing matches, even loosely: the site plainly doesn't have it. */
function NotFound({ query }: { query: string }) {
  return (
    <section className="status-note" role="note" style={{ maxWidth: '64ch' }}>
      <strong style={{ display: 'block' }}>The Shepherd’s Scholar doesn’t have anything on “{query}”.</strong>
      <span style={{ display: 'block', marginTop: 6 }}>
        It isn’t part of this site’s information yet. Search only shows what the site holds, so it won’t guess.
        Check the spelling, try a shorter word, or <Link to="/contact">suggest it</Link>.
      </span>
      <Covered compact />
    </section>
  );
}

/** What Search can find, and what's still to come. */
function Covered({ compact = false }: { compact?: boolean }) {
  return (
    <div style={{ marginTop: compact ? 14 : 0 }}>
      <p style={{ margin: 0, fontWeight: compact ? 500 : 400 }}>{compact ? 'Search covers:' : 'You can search:'}</p>
      <ul style={{ margin: '6px 0 0', paddingLeft: 20 }}>
        <li>Books of the Bible, by their modern or Douay-Rheims names, like Sirach or Ecclesiasticus</li>
        <li>People in the Bible, by any of their names</li>
        <li>Events in the Bible, like the Crucifixion or the return from exile</li>
        <li>Places named in the Bible, by their Bible name or today’s</li>
        <li>Archaeological finds, by name, place, museum, or what they show</li>
        <li>Glossary terms, like <ScholarDefinition term="artOssuary">ossuary</ScholarDefinition></li>
        <li>The site’s pages, like the guide to Mass or the daily readings</li>
      </ul>
    </div>
  );
}

const titleLink = { fontSize: 19, fontWeight: 600 } as const;
const detail = { margin: '4px 0 0', fontSize: 15, color: 'var(--muted)' } as const;
const linkButton = {
  font: 'inherit', padding: 0, background: 'none', border: 0, cursor: 'pointer', textAlign: 'left',
  color: 'var(--accent)', textDecoration: 'underline', textUnderlineOffset: 3,
} as const;
