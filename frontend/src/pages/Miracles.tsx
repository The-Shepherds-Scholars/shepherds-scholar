import { useId, useMemo, useState, type CSSProperties } from 'react';
import ScholarDefinition from '../components/ScholarDefinition';
import { BeingChecked, ComingSoon } from '../components/StatusTag';
import {
  CARLO_LIST_URL, CARLO_MIRACLES, CARLO_SITE, carloUrl, type CarloMiracle, type MiracleSection,
} from '../data/carloMiracles';
import './FaithPages.css';

// Ported from the "Miracles" artboard in the design canvas. Theme: Our Lady of Guadalupe (gown).
// The list is St. Carlo Acutis's: each row links to his page for that miracle (see data/carloMiracles.ts).

const PAGE_TOKENS = {
  '--fp-line': '#EAD9DC',
  '--fp-body': '#3D3437',
  '--fp-muted': '#5C5054',
  '--fp-accent-dark': '#82283A',
  '--fp-dark': '#2B2226',
  '--fp-on-dark': '#E6D9DC',
} as CSSProperties;

const SECTION_TITLE: Record<Exclude<MiracleSection, 'country'>, string> = {
  saints: 'Saints, mystics, and the Eucharist',
  ourLady: 'Our Lady and the Eucharist',
  communions: 'Miraculous Communions',
};

const ALL = '';
const COUNTRIES = [...new Set(CARLO_MIRACLES.filter((m) => m.section === 'country').map((m) => m.country!))].sort();

// Lowercase without accents, so "liege" finds Liège and "sokolka" finds Sokółka.
const fold = (s: string) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').replace(/ł/g, 'l').toLowerCase();
const haystack = (m: CarloMiracle) =>
  fold([m.title, m.name, m.when, m.country, m.where, m.summary, ...(m.people ?? [])].filter(Boolean).join(' '));

// Some of his pages tell two stories; say so, so the reader knows to scroll.
const SHARED = new Map<string, string[]>();
for (const m of CARLO_MIRACLES) SHARED.set(m.page, [...(SHARED.get(m.page) ?? []), m.name]);

function MiracleCard({ m, showCountry }: { m: CarloMiracle; showCountry?: boolean }) {
  const others = (SHARED.get(m.page) ?? []).filter((t) => t !== m.name);
  const place = [m.where, showCountry && m.country].filter(Boolean).join(', ');
  return (
    <li className="fp-miracle">
      {m.image ? (
        <figure className="fp-miracle-photo">
          <img src={m.image.src} alt={m.image.alt} loading="lazy" decoding="async" width={480} height={300} />
          <figcaption>
            Photo: {m.image.credit} · {m.image.license} ·{' '}
            <a href={m.image.page} target="_blank" rel="noreferrer">source</a>
          </figcaption>
        </figure>
      ) : (
        <div className="fp-miracle-photo fp-miracle-photo--none" aria-hidden="true">✠</div>
      )}
      <div className="fp-miracle-body">
        <p className="fp-miracle-when">{m.when ?? 'Date not given'}</p>
        <h4>{m.name}</h4>
        {place && <p className="fp-miracle-where">{place}</p>}
        <p className="fp-miracle-summary">{m.summary}</p>
        {m.people && m.people.length > 1 && <p className="fp-miracle-where">{m.people.join(' · ')}</p>}
        {others.length > 0 && <p className="fp-miracle-where">His page also tells: {others.join(' and ')}.</p>}
        <a className="fp-miracle-go" href={carloUrl(m)} target="_blank" rel="noreferrer" data-track="carlo-miracle">
          Read the full story on St. Carlo’s site<span aria-hidden="true"> ↗</span>
          <span className="visually-hidden"> (opens in a new tab)</span>
        </a>
      </div>
    </li>
  );
}

export default function Miracles() {
  const searchId = useId();
  const countryId = useId();
  const [query, setQuery] = useState('');
  const [country, setCountry] = useState(ALL);

  const shown = useMemo(() => {
    const q = fold(query.trim());
    return CARLO_MIRACLES.filter((m) => (!q || haystack(m).includes(q)) && (country === ALL || m.country === country));
  }, [query, country]);

  const byCountry = COUNTRIES.map((c) => [c, shown.filter((m) => m.section === 'country' && m.country === c)] as const)
    .filter(([, list]) => list.length > 0);
  const themed = (Object.keys(SECTION_TITLE) as Array<keyof typeof SECTION_TITLE>)
    .map((s) => [s, shown.filter((m) => m.section === s)] as const)
    .filter(([, list]) => list.length > 0);
  const placeCount = shown.filter((m) => m.section === 'country').length;

  return (
    <main className="fp" style={PAGE_TOKENS}>
      <h1>Miracles</h1>
      <p className="lead">
        <ScholarDefinition term="eucharisticMiracle">Eucharistic miracles</ScholarDefinition> from around the world,
        gathered by St. Carlo Acutis. Find one by place, country, or year, then read its full story on his site.
      </p>

      <section aria-labelledby="carlo-title" className="fp-card fp-feature">
        <h2 id="carlo-title">St. Carlo Acutis’s exhibition</h2>
        <p style={{ maxWidth: '64ch' }}>
          As a teenager, Carlo Acutis built a website and exhibition of Eucharistic miracles from around the world, with
          their history, photos, and the studies done on them. He died in 2006 at 15, and was{' '}
          <ScholarDefinition term="canonized">canonized</ScholarDefinition> in 2025 as the first millennial saint. This
          page lists his miracles so they’re easy to browse. Every story, photo, and source is his, on his site.
        </p>
        <a href={CARLO_SITE} target="_blank" rel="noreferrer">Visit St. Carlo’s site, miracolieucaristici.org</a>
      </section>

      <section className="fp-section" aria-labelledby="list-title">
        <h2 id="list-title">The miracles</h2>
        <p className="fp-intro">
          {COUNTRIES.length} countries, from Lanciano in about 750 to Legnica in 2013. Each one opens on St. Carlo’s site.
        </p>

        <form role="search" className="fp-filters" onSubmit={(e) => e.preventDefault()}>
          <label htmlFor={searchId}>
            Find a place, saint, or year
            <input
              id={searchId}
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Try Lanciano, Poland, 1300, blood, or Aquinas"
              autoComplete="off"
              maxLength={60}
            />
          </label>
          <label htmlFor={countryId}>
            Country
            <select id={countryId} value={country} onChange={(e) => setCountry(e.target.value)}>
              <option value={ALL}>All countries</option>
              {COUNTRIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </label>
        </form>

        <p className="fp-small" role="status" style={{ marginTop: 12 }}>
          {shown.length === 0
            ? 'No miracles match. Try another spelling, or clear the search.'
            : `Showing ${placeCount} ${placeCount === 1 ? 'miracle' : 'miracles'} by country`
              + (themed.length ? `, and ${shown.length - placeCount} more about saints, Our Lady, and Communion` : '')
              + '.'}
        </p>

        {byCountry.map(([c, list]) => (
          <div key={c} className="fp-country">
            <h3>{c} <span className="fp-count">{list.length}</span></h3>
            <ul className="fp-miracles">{list.map((m) => <MiracleCard key={m.title + m.page} m={m} />)}</ul>
          </div>
        ))}

        {themed.map(([s, list]) => (
          <div key={s} className="fp-country">
            <h3>{SECTION_TITLE[s]} <span className="fp-count">{list.length}</span></h3>
            {s === 'saints' && (
              <p className="fp-small" style={{ margin: '0 0 10px' }}>
                Holy men and women whose lives were marked by the Eucharist. Some are{' '}
                <ScholarDefinition term="blessed">Blessed</ScholarDefinition> or a{' '}
                <ScholarDefinition term="servantOfGod">Servant of God</ScholarDefinition>, steps on the way to being
                named a saint.
              </p>
            )}
            {s === 'communions' && (
              <p className="fp-small" style={{ margin: '0 0 10px' }}>
                Saints who are said to have received <ScholarDefinition term="communion">Communion</ScholarDefinition>{' '}
                in a miraculous way. Each of St. Carlo’s two pages tells several of their stories.
              </p>
            )}
            <ul className="fp-miracles">
              {list.map((m) => <MiracleCard key={m.title + m.page} m={m} showCountry={s === 'ourLady'} />)}
            </ul>
          </div>
        ))}

        <p className="fp-note">
          The list follows <a href={CARLO_LIST_URL} target="_blank" rel="noreferrer">St. Carlo’s own list</a>, which
          also has two introductory panels. If a link doesn’t open, his site may be busy; try again later.
        </p>
      </section>

      <section className="fp-section">
        <h2>How to read a miracle</h2>
        <p className="fp-intro">When you read one of these stories, keep three things apart.</p>
        <div className="fp-grid">
          <div className="fp-card">
            <h3>What was reported</h3>
            <p>The event as witnesses and records describe it: when, where, and who was there.</p>
          </div>
          <div className="fp-card">
            <h3>What was investigated</h3>
            <p>Who examined it, how, and what they found, including any medical or laboratory tests and their limits.</p>
          </div>
          <div className="fp-card">
            <h3>What faith says</h3>
            <p>What the Church concluded, and what believers see in it. This is where evidence ends and faith begins.</p>
          </div>
        </div>
      </section>

      <section className="fp-section">
        <h2>Healings and canonization miracles</h2>
        <div className="fp-card fp-record" style={{ maxWidth: 640 }}>
          <ComingSoon />
          <p className="fp-summary">
            Records of healings, such as those at Lourdes, and of the miracles that led to a saint being canonized, with
            who investigated them, what they concluded, and the sources.
          </p>
        </div>
      </section>

      <section aria-labelledby="science-title" className="fp-dark">
        <h2 id="science-title">What science can and can’t say</h2>
        <p>
          Doctors and scientists can show that they found no natural explanation for something, using the tools they have
          today. They cannot show that God caused it. That last step is faith.
        </p>
        <p>
          The Church judges approved miracles worthy of belief, but no Catholic is required to believe in any particular
          one. Catholics believe Christ is truly present in every Mass, miracle or not.
        </p>
      </section>

      <p className="fp-draft">
        <BeingChecked /> The names, places, and dates come from St. Carlo’s list and panels. Each short description was
        written with AI help from his panel, in our own words, and is being checked against it. The photos are from
        Wikimedia Commons, not from his exhibition, and show the place, church, or person.
      </p>
    </main>
  );
}
