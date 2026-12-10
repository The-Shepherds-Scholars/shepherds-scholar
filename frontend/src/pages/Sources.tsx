import type { ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import ScholarDefinition from '../components/ScholarDefinition';
import Skeleton from '../components/Skeleton';
import { BeingChecked, ComingSoon } from '../components/StatusTag';
import { apiGet } from '../lib/api';

// Sources and APIs, styled after the design concept (page 13) and wireframe 11.
// Static list in v1 (later GET /api/v1/sources?type=dataset). Rows marked `planned` are in the concept
// but not used by the site yet; they say so until the map and timeline use them.
// The Bible translations section carries the full citation API.Bible's Acceptable Use requires.
interface Translation {
  code: string;
  name: string;
  source: 'local' | 'api_bible';
  license: string;
  translated_from: string | null;
  copyright_notice: string | null;
  citation: string | null;
}

const SOURCES: Array<{ name: string; url: string; provides: ReactNode; license: string; planned?: boolean; checking?: boolean }> = [
  { name: 'Douay-Rheims Bible, Challoner revision', url: 'https://github.com/scrollmapper/bible_databases', provides: <>The Scripture text, all 73 books, including the <ScholarDefinition term="deuterocanonical">deuterocanonical</ScholarDefinition> ones</>, license: 'Public domain' },
  { name: 'USCCB daily readings', url: 'https://bible.usccb.org/daily-bible-reading', provides: <>The day’s <ScholarDefinition term="mass">Mass</ScholarDefinition> readings from the <ScholarDefinition term="lectionary">lectionary</ScholarDefinition>, linked rather than copied</>, license: 'Copyright USCCB; linked only' },
  { name: 'The Roman Missal, English translation (ICEL)', url: 'https://www.usccb.org/prayer-and-worship/the-mass/order-of-mass', provides: 'The short prayers and responses quoted in the Guide to Mass; longer prayers link to the USCCB', license: '© 2010 ICEL; short excerpts, credited' },
  { name: 'Catholic Mass 101 (Ascension Presents)', url: 'https://www.youtube.com/watch?v=RS8NrJ0Y5O8', provides: 'The video on the Guide to Mass, played from YouTube only when you press play', license: 'Embedded under YouTube’s terms; not copied' },
  { name: 'API.Bible', url: 'https://api.bible', provides: <>The <ScholarDefinition term="nltCatholic">New Living Translation, Catholic Edition</ScholarDefinition>, with the <ScholarDefinition term="deuterocanonical">deuterocanonical</ScholarDefinition> books, behind the “Read in modern English” button on each passage</>, license: 'Per-translation license, non-commercial use' },
  { name: 'OpenBible.info Bible Geocoding Data', url: 'https://www.openbible.info/geo/', provides: 'Every place on the then-and-now map: where it was, how confident scholars are, and the verses that name it', license: 'CC BY 4.0' },
  { name: 'Theographic Bible Metadata, by Robert Rouse', url: 'https://github.com/robertrouse/theographic-bible-metadata', provides: <>Every person and event named in the Bible, with their verses. It covers the 66 books of the Protestant Bible, so people and events from the <ScholarDefinition term="deuterocanonical">deuterocanonical</ScholarDefinition> books are added by hand. Its dates are left out, because they follow a 17th-century chronology, and so are its family links where they go against Church teaching (it lists the “brethren of the Lord” as Mary’s sons). The people and events files this site builds from it are shared under the same license</>, license: 'CC BY-SA 4.0' },
  { name: 'Catholic Encyclopedia (1913), at New Advent', url: 'https://www.newadvent.org/cathen/', provides: <>A link on about 130 people’s pages to their article in the <ScholarDefinition term="catholicEncyclopedia">Catholic Encyclopedia</ScholarDefinition>, matched through Wikidata and checked by hand</>, license: 'Public domain; linked, not copied' },
  { name: 'The Eucharistic Miracles of the World, by St. Carlo Acutis', url: 'https://www.miracolieucaristici.org', provides: <>The list of <ScholarDefinition term="eucharisticMiracle">Eucharistic miracles</ScholarDefinition> on the Miracles page: each one’s name, date, and place, with a short description in our own words, linking to its full story on his site</>, license: 'Linked, not copied', checking: true },
  { name: 'Ancient writers: Josephus, Tacitus, Philo, Polybius, and Augustus', url: 'https://www.gutenberg.org/ebooks/2848', provides: <>Evidence from outside the Bible for people and events, each linked to a free English translation (Whiston’s Josephus, Yonge’s Philo, Paton’s Polybius, and others)</>, license: 'Public-domain translations', checking: true },
  { name: 'Digital Atlas of the Roman Empire', url: 'https://dh.gu.se/dare/', provides: 'The Roman-era map', license: 'CC BY 4.0, per the most recent notice', checking: true },
  { name: 'OpenStreetMap contributors', url: 'https://www.openstreetmap.org/copyright', provides: 'Today’s map, and the churches on the Support a parish map (searched through the Overpass API), and finding a typed address (Nominatim, with suggestions from Photon by Komoot)', license: 'ODbL' },
  { name: 'Leaflet', url: 'https://leafletjs.com', provides: 'The interactive maps', license: 'BSD 2-Clause' },
  { name: 'Wikidata', url: 'https://www.wikidata.org', provides: 'Archaeological finds on the then-and-now map, the museum and find spot of hand-picked ones, and which artwork shows each hand-picked person', license: 'CC0' },
  { name: 'Wikimedia Commons', url: 'https://commons.wikimedia.org', provides: 'Photos of archaeological finds, artworks of people, and the churches and saints on the Miracles page, linked rather than copied, each credited with its maker and license', license: 'Per photo, often CC BY or CC BY-SA' },
  { name: 'OpenAlex', url: 'https://openalex.org', provides: 'Finding scholarly research', license: 'CC0', planned: true },
  { name: 'catholic-mass-readings (Python package)', url: 'https://pypi.org/project/catholic-mass-readings/', provides: <>Reads the <ScholarDefinition term="usccb" /> readings page once a day</>, license: 'Open source (Apache 2.0)' },
];

export default function Sources() {
  const { data, isPending, isError } = useQuery({
    queryKey: ['translations'],
    queryFn: () => apiGet<Translation[]>('/translations'),
    staleTime: 24 * 60 * 60 * 1000,
  });

  return (
    <main>
      <h1 className="title-rule">Sources and APIs</h1>
      <p style={{ margin: '20px 0 0', maxWidth: '56ch' }}>
        The data behind this site comes from open projects and{' '}
        <ScholarDefinition term="publicDomain">public-domain</ScholarDefinition> texts. Each one is credited wherever
        it appears.
      </p>

      <div className="table-wrap" style={{ marginTop: 32 }}>
        <table className="table">
          <thead>
            <tr>
              <th>Source</th>
              <th>What it provides</th>
              <th>License or terms</th>
            </tr>
          </thead>
          <tbody>
            {SOURCES.map((s) => (
              <tr key={s.name}>
                <td>
                  <a href={s.url}>{s.name}</a>
                  {s.planned && <> <ComingSoon /></>}
                </td>
                <td>{s.provides}</td>
                <td>
                  {s.license}
                  {s.checking && <> <BeingChecked /></>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="small-note" style={{ marginTop: 14 }}>
        Something missing or credited wrongly? <Link to="/contact">Let me know</Link>.
      </p>

      <section style={{ marginTop: 48, maxWidth: '64ch' }}>
        <h2 style={{ margin: 0, fontSize: 28 }}>Visit counts</h2>
        <p>
          To learn which pages help people most, the site counts page views and clicks as daily totals, such as
          “14 visits to the map today.” It doesn’t use cookies or store anything that identifies you, and it never
          reads what you type. If your browser sends Do Not Track or Global Privacy Control, you aren’t counted.
        </p>
      </section>

      <section style={{ marginTop: 48 }}>
        <h2 style={{ margin: 0, fontSize: 28 }}>Bible translations</h2>
        <p style={{ maxWidth: '64ch' }}>
          Copyrighted translations are provided by <a href="https://api.bible">API.Bible</a> and shown exactly as
          supplied, without changes.
        </p>
        {isPending && <Skeleton height={120} />}
        {isError && <p>The list of translations couldn’t be loaded. Please try again later.</p>}
        <div style={{ display: 'grid', gap: 14 }}>
          {data?.map((t) => (
            <article key={t.code} className="card">
              <h3 style={{ margin: '0 0 6px', fontSize: 20 }}>
                {t.name} ({t.code})
              </h3>
              <p style={{ margin: 0 }} className="muted">
                {t.license}
                {t.translated_from ? `. Translated from ${t.translated_from}.` : '.'}
              </p>
              {(t.citation ?? t.copyright_notice) && (
                <p style={{ margin: '10px 0 0', fontSize: 15 }}>{t.citation ?? t.copyright_notice}</p>
              )}
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
