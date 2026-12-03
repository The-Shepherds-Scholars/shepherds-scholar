import { describe, expect, it } from 'vitest';
import places from '../../public/data/places.json';
import artifacts from '../../public/data/artifacts.json';
import { MAX_QUERY, buildIndex, closeMatches, distance, normalize, search, type SearchItem } from './search';

// Tests for site search (src/lib/search.ts). Run with `npm test`; the Checks workflow runs them on
// every push.
//
// The first tests use a few made-up items, so they never change when the weekly data does. The
// stress tests use the real map data, copied ten times over, and fail if search gets too slow.

const item = (kind: SearchItem['kind'], title: string, aliases: string[] = [], text: string[] = []): SearchItem =>
  ({ kind, id: `${kind}:${title}`, title, aliases, text });

const SAMPLE = [
  item('place', 'Capernaum', ['Capharnaum', 'Kfar Nahum']),
  item('place', 'Nazareth'),
  item('place', 'Jerusalem', ['Hierosolyma']),
  item('place', 'Angle (in Jerusalem)'),
  item('place', 'Ma‘ale Adummim'),
  item('find', 'Pilate Stone', [], ['Caesarea', 'Israel Museum, Jerusalem', 'Pontius Pilate was a real Roman governor']),
  item('find', 'Capernaum synagogue', [], ['Capernaum']),
  item('term', 'Mass', [], ['The Catholic Church’s central act of worship']),
  item('page', 'Angels and demons', ['michael', 'gabriel', 'raphael']),
];
const sample = buildIndex(SAMPLE);
const titles = (hits: Array<{ item: SearchItem }>) => hits.map((h) => h.item.title);

describe('normalize', () => {
  it('ignores case, accents, and punctuation', () => {
    expect(normalize('  Ma‘ale  Adummim! ')).toBe('maale adummim');
    expect(normalize('Béthanie')).toBe('bethanie');
    expect(normalize("St. Peter's")).toBe('st peters');
  });
});

describe('search', () => {
  it('puts an exact name first', () => {
    expect(titles(search(sample, 'capernaum'))[0]).toBe('Capernaum');
  });

  it('finds an item by another of its names', () => {
    expect(titles(search(sample, 'hierosolyma'))).toEqual(['Jerusalem']);
  });

  it('matches the start of a name as you type', () => {
    expect(titles(search(sample, 'jerus'))[0]).toBe('Jerusalem');
  });

  it('ranks a match in a name above a match in a description', () => {
    expect(titles(search(sample, 'jerusalem'))).toEqual(['Jerusalem', 'Angle (in Jerusalem)', 'Pilate Stone']);
  });

  it('needs every word of the search to appear', () => {
    expect(titles(search(sample, 'israel museum'))).toEqual(['Pilate Stone']);
    expect(search(sample, 'israel nazareth')).toEqual([]);
  });

  it('finds a page by its search words', () => {
    expect(titles(search(sample, 'Michael'))).toEqual(['Angels and demons']);
  });

  it('ignores accents and punctuation in the search too', () => {
    expect(titles(search(sample, "ma'ale"))).toEqual(['Ma‘ale Adummim']);
  });

  it('finds nothing for an empty search or nonsense', () => {
    expect(search(sample, '   ')).toEqual([]);
    expect(search(sample, 'xyzzy')).toEqual([]);
  });
});

describe('closeMatches', () => {
  it('finds names spelled almost the same', () => {
    expect(titles(closeMatches(sample, 'capernum'))).toContain('Capernaum');
    expect(titles(closeMatches(sample, 'nazereth'))[0]).toBe('Nazareth');
    expect(titles(closeMatches(sample, 'jeruslaem'))[0]).toBe('Jerusalem'); // two letters swapped
  });

  it('suggests nothing for nonsense', () => {
    expect(closeMatches(sample, 'xyzzy')).toEqual([]);
    expect(closeMatches(sample, 'quantum physics')).toEqual([]);
  });

  it('never guesses from a short word', () => {
    expect(closeMatches(sample, 'mas')).toEqual([]);
  });
});

describe('distance', () => {
  it('counts changed, added, removed, and swapped letters', () => {
    expect(distance('nazareth', 'nazareth', 2)).toBe(0);
    expect(distance('nazereth', 'nazareth', 2)).toBe(1);
    expect(distance('capernum', 'capernaum', 2)).toBe(1);
    expect(distance('jeruslaem', 'jerusalem', 2)).toBe(1);
  });

  it('stops early once past the limit', () => {
    expect(distance('a', 'abcdefgh', 2)).toBe(3);
  });
});

describe('the 100-letter limit', () => {
  it('searches only the first 100 letters', () => {
    const long = 'capernaum ' + 'x'.repeat(5000);
    expect(normalize(long.slice(0, MAX_QUERY))).toHaveLength(MAX_QUERY);
    expect(search(sample, long)).toEqual([]); // the x's are still a word, so nothing matches all words
  });
});

// ---- Stress tests ----------------------------------------------------------------------------
// The real places and finds, copied ten times (about 14,000 items), as a stand-in for the site
// growing. Limits are generous (normal times are 5 to 30 ms) so a slow test machine doesn't fail
// by accident, but a change that makes search many times slower does.

interface PlaceRow { slug: string; name: string; ancient_name: string; modern_name: string | null; place_type: string }
interface FindRow { slug: string; name: string; place_name: string | null; museum: string | null; significance: string | null; description: string | null }

const realItems: SearchItem[] = [
  ...(places as PlaceRow[]).map((p) => item('place', p.name, [p.ancient_name, p.modern_name ?? ''], [p.place_type])),
  ...(artifacts as FindRow[]).map((a) =>
    item('find', a.name, [], [a.place_name ?? '', a.museum ?? '', a.significance ?? '', a.description ?? ''])),
];
const TIMES = 10;
const big = buildIndex(
  Array.from({ length: TIMES }, (_, k) => realItems.map((x) => ({ ...x, id: `${x.id}#${k}` }))).flat(),
);

/** The slowest of a few runs, in milliseconds, after one warm-up run. */
function slowest(fn: () => unknown, runs = 5): number {
  fn();
  let worst = 0;
  for (let i = 0; i < runs; i++) {
    const t = performance.now();
    fn();
    worst = Math.max(worst, performance.now() - t);
  }
  return worst;
}

describe(`stress: ${TIMES} times today's places and finds`, () => {
  it('has the real data to test with', () => {
    expect(realItems.length).toBeGreaterThan(1000);
    expect(titles(search(big, 'capernaum'))).toContain('Capernaum');
  });

  it('builds the search list quickly', () => {
    expect(slowest(() => buildIndex(big.items.map((p) => p.item)), 3)).toBeLessThan(500);
  });

  it.each(['j', 'jerus', 'jerusalem', 'the stone of the high priest in jerusalem'])(
    'searches for "%s" in under 50 ms', (q) => {
      expect(slowest(() => search(big, q))).toBeLessThan(50);
    },
  );

  it.each(['capernum', 'nazereth', 'xyzzyqwertyuiop'])(
    'looks for close spellings of "%s" in under 200 ms', (q) => {
      expect(slowest(() => closeMatches(big, q))).toBeLessThan(200);
    },
  );

  it('handles a pasted page of text in under 200 ms', () => {
    const paste = Array.from({ length: 2000 }, (_, i) => `wordsalad${i}`).join(' ');
    expect(slowest(() => {
      search(big, paste);
      closeMatches(big, paste);
    }, 3)).toBeLessThan(200);
  });
});
