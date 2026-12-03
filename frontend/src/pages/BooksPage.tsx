import { Link } from 'react-router-dom';
import ScholarDefinition from '../components/ScholarDefinition';
import Skeleton from '../components/Skeleton';
import { useBooks, type BookSummary } from '../lib/books';

// All 73 books of the Catholic Bible, in order, with the deuterocanonical books marked.

export default function BooksPage() {
  const { data, isPending, isError } = useBooks();
  return (
    <main>
      <h1>Books of the Bible</h1>
      <p className="lead">
        The 73 books of the Catholic Bible: 46 in the Old Testament, including the seven{' '}
        <ScholarDefinition term="deuterocanonical">deuterocanonical</ScholarDefinition> books, and 27 in the New. Choose
        one to read it, and to see the people and events in it.
      </p>
      {isPending && <Skeleton height={200} />}
      {isError && <p>The books couldn’t be loaded. Please try again in a minute.</p>}
      {data && (
        <div style={{ display: 'grid', gap: 32, marginTop: 28, gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 340px), 1fr))', alignItems: 'start' }}>
          <Testament title="Old Testament" books={data.filter((b) => b.testament === 'OT')} />
          <Testament title="New Testament" books={data.filter((b) => b.testament === 'NT')} />
        </div>
      )}
    </main>
  );
}

function Testament({ title, books }: { title: string; books: BookSummary[] }) {
  return (
    <section>
      <h2 style={{ margin: '0 0 12px' }}>{title} <span className="small-note">({books.length})</span></h2>
      <ol style={{ margin: 0, paddingLeft: 24, display: 'grid', gap: 6 }}>
        {books.map((b) => (
          <li key={b.slug}>
            <Link to={`/books/${b.slug}`}>{b.name}</Link>
            {b.canon_status === 'deuterocanonical' && <span className="small-note"> · deuterocanonical</span>}
            {b.other_names[0] && <span className="small-note"> · also {b.other_names[0]}</span>}
          </li>
        ))}
      </ol>
    </section>
  );
}
