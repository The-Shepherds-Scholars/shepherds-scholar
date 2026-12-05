import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import ScholarDefinition from '../components/ScholarDefinition';
import BackLink from '../components/BackLink';
import Skeleton from '../components/Skeleton';
import { BeingChecked } from '../components/StatusTag';
import { subhead } from '../components/Evidence';
import { PassageText } from '../features/scripture/PassageText';
import { useBook } from '../lib/books';

// One book of the Bible: what it is, its chapters (each opens in the Douay-Rheims), and the
// people and events in it, each linking to their own page.

export default function BookPage() {
  const { slug } = useParams();
  const { data: b, isPending, isError } = useBook(slug);
  const [open, setOpen] = useState<number | null>(null);
  const [lastSlug, setLastSlug] = useState(slug);
  if (slug !== lastSlug) {
    setLastSlug(slug);
    setOpen(null);
  }

  if (isPending) {
    return <main style={{ display: 'grid', gap: 14 }}><Skeleton width="40%" height={44} /><Skeleton height={120} /></main>;
  }
  if (isError || !b) {
    return (
      <main>
        <BackLink />
        <h1>Book not found</h1>
        <p className="lead">See <Link to="/books">all the books of the Bible</Link>.</p>
      </main>
    );
  }
  const chapter = b.chapters.find((c) => c.number === open);

  return (
    <main>
      <BackLink />
      <p className="small-note" style={{ margin: 0 }}>
        <Link to="/books">Books of the Bible</Link> · {b.testament === 'OT' ? 'Old Testament' : 'New Testament'}
      </p>
      <h1 style={{ margin: '2px 0 0' }}>{b.name}</h1>
      {b.other_names.length > 0 && <p className="muted" style={{ margin: '6px 0 0' }}>Also called {b.other_names.join(', ')}</p>}
      {b.description && (
        <p className="lead" style={{ marginTop: 16 }}>
          {b.description}{b.notes_status === 'draft' && <> <BeingChecked /></>}
        </p>
      )}

      <dl style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '6px 20px', margin: '18px 0 0', maxWidth: 720 }}>
        {b.canon_status === 'deuterocanonical' && (
          <>
            <dt className="muted">In the Bible</dt>
            <dd style={{ margin: 0 }}>
              <ScholarDefinition term="deuterocanonical">Deuterocanonical</ScholarDefinition>: in Catholic Bibles, not in most Protestant ones
            </dd>
          </>
        )}
        {b.has_greek_additions && (
          <>
            <dt className="muted">Greek parts</dt>
            <dd style={{ margin: 0 }}>Catholic Bibles include passages that survive in Greek</dd>
          </>
        )}
        {b.original_language && (
          <>
            <dt className="muted">Written in</dt>
            <dd style={{ margin: 0 }}>{b.original_language}{b.language_note && <span className="muted">. {b.language_note}</span>}</dd>
          </>
        )}
        <dt className="muted">Chapters</dt>
        <dd style={{ margin: 0 }}>{b.chapter_count}</dd>
      </dl>

      {b.chapters.length > 0 && (
        <section style={{ marginTop: 28 }}>
          <h2 style={subhead}>Read it in the Douay-Rheims</h2>
          <div role="group" aria-label="Chapters" style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            {b.chapters.map((c) => (
              <button key={c.number} type="button" aria-pressed={open === c.number} onClick={() => setOpen(open === c.number ? null : c.number)}
                      style={{ minWidth: 44, minHeight: 40, font: 'inherit', fontSize: 15, borderRadius: 8, cursor: 'pointer',
                               border: '1px solid var(--line)', background: open === c.number ? 'var(--accent)' : 'var(--surface)',
                               color: open === c.number ? '#fff' : 'inherit' }}>
                {c.number}
              </button>
            ))}
          </div>
          {chapter && (
            <div style={{ marginTop: 16, borderTop: '1px solid var(--line)', paddingTop: 16, maxWidth: '70ch' }}>
              <PassageText passageId={chapter.passage_id} />
            </div>
          )}
        </section>
      )}

      <div style={{ display: 'grid', gap: 28, marginTop: 28, alignItems: 'start', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 300px), 1fr))' }}>
        {b.events.length > 0 && (
          <section>
            <h2 style={subhead}>Events ({b.events.length})</h2>
            <ul style={{ margin: 0, paddingLeft: 20, display: 'grid', gap: 4 }}>
              {b.events.map((e) => <li key={e.slug}><Link to={`/events/${e.slug}`}>{e.title}</Link></li>)}
            </ul>
          </section>
        )}
        {b.people.length > 0 && (
          <section>
            <h2 style={subhead}>People{b.people_total > b.people.length ? ` (the ${b.people.length} named most, of ${b.people_total})` : ` (${b.people_total})`}</h2>
            <ul style={{ margin: 0, paddingLeft: 20, display: 'grid', gap: 4 }}>
              {b.people.map((p) => <li key={p.slug}><Link to={`/people/${p.slug}`}>{p.title}</Link></li>)}
            </ul>
          </section>
        )}
      </div>
    </main>
  );
}
