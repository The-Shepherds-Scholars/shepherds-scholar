import { Link, useParams } from 'react-router-dom';
import { ClaimLabel } from '../components/ClaimLabel';
import BackLink from '../components/BackLink';
import Skeleton from '../components/Skeleton';
import { BeingChecked } from '../components/StatusTag';
import { ArtifactEvidence, PassageLinks, SourceEvidence, subhead } from '../components/Evidence';
import { useEvent } from '../lib/people';

// One event in the Bible (wireframe 3): the passages that tell it, who took part, where it
// happened on the map, and any statements about it from history, each labeled and backed by
// its finds and ancient writers.

export default function EventPage() {
  const { slug } = useParams();
  const { data: e, isPending, isError } = useEvent(slug);

  if (isPending) {
    return (
      <main style={{ display: 'grid', gap: 14 }}>
        <Skeleton width="50%" height={44} />
        <Skeleton height={120} />
      </main>
    );
  }
  if (isError || !e) {
    return (
      <main>
        <BackLink fallback="/search" fallbackLabel="Search" />
        <h1>Event not found</h1>
        <p className="lead">This event isn’t on the site. Try <Link to="/search">searching</Link> for it.</p>
      </main>
    );
  }

  return (
    <main>
      <BackLink fallback="/search" fallbackLabel="Search" />
      <p className="small-note" style={{ margin: 0 }}>Event in the Bible</p>
      <h1 style={{ margin: '2px 0 0' }}>{e.title}</h1>
      {e.date_label ? (
        <p className="muted" style={{ margin: '6px 0 0' }}>{e.date_label}</p>
      ) : (
        e.first_reference && <p className="muted" style={{ margin: '6px 0 0' }}>Told in {e.first_reference}</p>
      )}
      {e.summary && <p className="lead" style={{ marginTop: 16 }}>{e.summary}</p>}

      <div style={{ display: 'grid', gap: 28, marginTop: 24, alignItems: 'start', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 340px), 1fr))' }}>
        <div style={{ display: 'grid', gap: 22, minWidth: 0 }}>
          {e.passages.length > 0 && (
            <section>
              <h2 style={subhead}>Read it in Scripture</h2>
              <PassageLinks passages={e.passages} />
            </section>
          )}

          <section>
            <h2 style={subhead}>What history can show</h2>
            {e.claims.length === 0 ? (
              <p style={{ margin: 0 }}>
                No evidence from outside the Bible is on this site for this event yet. Most events in the Bible left
                no trace that archaeology or other ancient writers could record.
              </p>
            ) : (
              <div style={{ display: 'grid', gap: 22 }}>
                {e.claims.map((c) => (
                  <article key={c.statement} className="card" style={{ padding: '18px 20px' }}>
                    <ClaimLabel type={c.claim_type} />
                    <p style={{ margin: '10px 0 0', fontSize: 19 }}>{c.statement}</p>
                    {c.rationale && <p className="muted" style={{ margin: '6px 0 0', fontSize: 16 }}>{c.rationale}</p>}
                    <div style={{ display: 'grid', gap: 14, marginTop: 14 }}>
                      {c.artifacts.length > 0 && <ArtifactEvidence items={c.artifacts} />}
                      {c.sources.length > 0 && <SourceEvidence items={c.sources} />}
                    </div>
                  </article>
                ))}
                <p className="small-note" style={{ margin: 0 }}>
                  <BeingChecked /> Written with AI help, and still being checked against sources.
                </p>
              </div>
            )}
          </section>
        </div>

        <div style={{ display: 'grid', gap: 22, minWidth: 0 }}>
          {e.people.length > 0 && (
            <section>
              <h2 style={subhead}>People</h2>
              <ul style={{ margin: 0, paddingLeft: 20, display: 'grid', gap: 4 }}>
                {e.people.map((p) => <li key={p.slug}><Link to={`/people/${p.slug}`}>{p.title}</Link></li>)}
              </ul>
            </section>
          )}
          {e.places.length > 0 && (
            <section>
              <h2 style={subhead}>Where it happened</h2>
              <ul style={{ margin: 0, paddingLeft: 20, display: 'grid', gap: 4 }}>
                {e.places.map((p) => <li key={p.slug}><Link to={`/map?place=${encodeURIComponent(p.slug)}`}>{p.title}</Link> (on the map)</li>)}
              </ul>
            </section>
          )}
        </div>
      </div>

      <p className="small-note" style={{ marginTop: 32, paddingTop: 12, borderTop: '1px solid var(--line)' }}>
        {e.data_source === 'theographic' && (
          <>
            Event, verses, and people from{' '}
            <a href={e.source_url ?? 'https://github.com/robertrouse/theographic-bible-metadata'} target="_blank" rel="noreferrer">Theographic Bible Metadata</a>{' '}
            by Robert Rouse,{' '}
            <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noreferrer">CC BY-SA 4.0</a>.
            Its dates aren’t shown, because they come from a 17th-century chronology.{' '}
          </>
        )}
        <Link to="/sources">All sources</Link>
      </p>
    </main>
  );
}
