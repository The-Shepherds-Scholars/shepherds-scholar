import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import ScholarDefinition from '../components/ScholarDefinition';
import BackLink from '../components/BackLink';
import Skeleton from '../components/Skeleton';
import { BeingChecked } from '../components/StatusTag';
import { ArtifactEvidence, Artwork, PassageLinks, SourceEvidence, subhead } from '../components/Evidence';
import { ATTESTED, usePerson } from '../lib/people';

// One person named in the Bible: what Scripture says (the verses that name them), and what
// survives about them from outside the Bible (finds and ancient writers), each with its source.
// Everyone in the Bible has a page; most have verses only. Nothing here names a particular person:
// it shows whatever the person's data holds.

export default function PersonPage() {
  const { slug } = useParams();
  const { data: p, isPending, isError } = usePerson(slug);

  if (isPending) {
    return (
      <main style={{ display: 'grid', gap: 14 }}>
        <Skeleton width="40%" height={44} />
        <Skeleton height={120} />
      </main>
    );
  }
  if (isError || !p) {
    return (
      <main>
        <BackLink fallback="/search" fallbackLabel="Search" />
        <h1>Person not found</h1>
        <p className="lead">This person isn’t on the site. Try <Link to="/search">searching</Link> by another name.</p>
      </main>
    );
  }

  const attested = ATTESTED[p.attested_outside_scripture];
  const hasEvidence = p.artifacts.length > 0 || p.sources.length > 0;
  const artwork = p.image_url && p.image_license && p.image_source_url;

  return (
    <main>
      <BackLink fallback="/search" fallbackLabel="Search" />
      <p className="small-note" style={{ margin: 0 }}>Person in the Bible</p>
      <h1 style={{ margin: '2px 0 0' }}>{p.name}</h1>
      {p.alternate_names.length > 0 && (
        <p className="muted" style={{ margin: '6px 0 0' }}>Also called {p.alternate_names.join(', ')}</p>
      )}

      <div style={{ display: 'grid', gap: 28, marginTop: 24, alignItems: 'start', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 340px), 1fr))' }}>
        <div style={{ display: 'grid', gap: 22, minWidth: 0 }}>
          <dl style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '6px 20px', margin: 0 }}>
            <dt className="muted">In Scripture</dt>
            <dd style={{ margin: 0 }}>{namedIn(p.verse_count, p.passages.length)}</dd>
            <dt className="muted">Outside it</dt>
            <dd style={{ margin: 0 }}><ScholarDefinition term={attested.term}>{attested.label}</ScholarDefinition></dd>
          </dl>

          {p.description && (
            <p style={{ margin: 0, fontSize: 19 }}>
              {p.description}
              {p.notes_status === 'draft' && <> <BeingChecked /></>}
            </p>
          )}

          {p.passages.length > 0 && (
            <section>
              <h2 style={subhead}>Read it in Scripture</h2>
              <PassageLinks passages={p.passages} total={p.verse_count} />
            </section>
          )}

          <section>
            <h2 style={subhead}>Evidence outside the Bible</h2>
            {hasEvidence ? (
              <div style={{ display: 'grid', gap: 16 }}>
                {p.artifacts.length > 0 && <ArtifactEvidence items={p.artifacts} />}
                {p.sources.length > 0 && <SourceEvidence items={p.sources} />}
                <p className="small-note" style={{ margin: 0 }}>
                  <BeingChecked /> Chosen and described with AI help, and still being checked against sources.
                </p>
              </div>
            ) : (
              <p style={{ margin: 0 }}>
                None on this site yet. That isn’t evidence against them: few people of the ancient world left any
                record outside the Bible.
              </p>
            )}
          </section>

          {p.events.length > 0 && (
            <section>
              <h2 style={subhead}>Events</h2>
              <ul style={{ margin: 0, paddingLeft: 20, display: 'grid', gap: 4 }}>
                {p.events.map((e) => <li key={e.slug}><Link to={`/events/${e.slug}`}>{e.title}</Link></li>)}
              </ul>
            </section>
          )}
        </div>

        <div style={{ display: 'grid', gap: 22, minWidth: 0 }}>
          {artwork && (
            <Artwork name={p.name} url={p.image_url!} license={p.image_license!} credit={p.image_credit} sourceUrl={p.image_source_url!} />
          )}
          {p.dictionary_text && (
            <section className="card" style={{ padding: '18px 20px' }}>
              <h2 style={subhead}>
                From <ScholarDefinition term="eastons">Easton’s Bible Dictionary</ScholarDefinition> (1897)
              </h2>
              <DictionaryText text={p.dictionary_text} />
              <p className="small-note" style={{ margin: '12px 0 0' }}>
                Written in 1897 and shown as it was written. Its dates and views haven’t been checked.
              </p>
            </section>
          )}
        </div>
      </div>

      <p className="small-note" style={{ marginTop: 32, paddingTop: 12, borderTop: '1px solid var(--line)' }}>
        {p.data_source === 'theographic' && (
          <>
            People, verses, and dictionary text from{' '}
            <a href={p.source_url ?? 'https://theographic.netlify.app'} target="_blank" rel="noreferrer">Theographic Bible Metadata</a>{' '}
            by Robert Rouse,{' '}
            <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noreferrer">CC BY-SA 4.0</a>.{' '}
          </>
        )}
        {p.wikidata_id && (
          <>
            <a href={`https://www.wikidata.org/wiki/${p.wikidata_id}`} target="_blank" rel="noreferrer">Wikidata</a> (CC0).{' '}
          </>
        )}
        <Link to="/sources">All sources</Link>
      </p>
    </main>
  );
}

/** The dictionary entry: the first paragraph, and the rest on request, so a long entry doesn't crowd the page. */
function DictionaryText({ text }: { text: string }) {
  const [all, setAll] = useState(false);
  const paragraphs = text.split('\n\n');
  const shown = all ? paragraphs : paragraphs.slice(0, 1);
  return (
    <>
      {shown.map((para, i) => <p key={i} style={{ margin: i ? '10px 0 0' : 0, fontSize: 16 }}>{para}</p>)}
      {paragraphs.length > 1 && (
        <button type="button" aria-expanded={all} onClick={() => setAll(!all)}
                style={{ font: 'inherit', fontSize: 15, marginTop: 8, padding: 0, background: 'none', border: 0, cursor: 'pointer', color: 'var(--accent)', textDecoration: 'underline' }}>
          {all ? 'Show less' : 'Read the whole entry'}
        </button>
      )}
    </>
  );
}

/** "Named in 54 verses", or for hand-added people, whose verses are listed by chapter, "In 3 chapters". */
function namedIn(verses: number, passages: number) {
  if (verses > 0) return verses === 1 ? 'Named in 1 verse' : `Named in ${verses} verses`;
  return passages === 1 ? 'In 1 chapter' : `In ${passages} chapters`;
}
