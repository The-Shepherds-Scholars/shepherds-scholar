// Site search over data the site already has: people and events, places and finds (the same /data files the map
// uses), glossary terms, and the site's pages. It runs in the browser, so it's instant and never
// wakes the API. There is no AI: results are only what the site holds.
//
// Matching, in order:
//   1. Matches: every word of the search appears in an item's name or its other text.
//   2. Close matches: if there are no matches, names spelled within a few letters of the search
//      ("Capernum" finds Capernaum).
//   3. Neither: the page says the site doesn't have that.
//
// Speed: about 1 ms a search with today's ~1,400 items, and about 5 ms with ten times as many.
// Close matches are slower (about 3 ms today, 30 ms at ten times), so searches are cut to
// MAX_QUERY letters: a pasted page of text can't freeze the browser.

export const MAX_QUERY = 100;

export type SearchKind = 'book' | 'person' | 'event' | 'place' | 'find' | 'term' | 'page';

export interface SearchItem {
  kind: SearchKind;
  id: string;
  title: string;
  /** Other names for the item, matched almost as strongly as the title. */
  aliases: string[];
  /** Descriptions and other text, matched only as a last resort. */
  text: string[];
}

export interface SearchHit<T extends SearchItem = SearchItem> {
  item: T;
  score: number;
}

/** Lowercase, without accents or punctuation, so "Ma‘ale" matches "maale" and "St." matches "st". */
export function normalize(s: string): string {
  return s
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[’'‘`]/g, '')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();
}

function words(s: string): string[] {
  return s ? s.split(' ') : [];
}

interface Prepared<T extends SearchItem> {
  item: T;
  title: string;
  names: string[]; // title and aliases
  nameWords: string[];
  all: string; // every field, for "every word appears somewhere"
}

export interface SearchIndex<T extends SearchItem> {
  items: Prepared<T>[];
}

export function buildIndex<T extends SearchItem>(items: T[]): SearchIndex<T> {
  return {
    items: items.map((item) => {
      const title = normalize(item.title);
      const names = [title, ...item.aliases.map(normalize)].filter(Boolean);
      return {
        item,
        title,
        names,
        nameWords: [...new Set(names.flatMap(words))],
        all: [...names, ...item.text.map(normalize)].join(' '),
      };
    }),
  };
}

function score<T extends SearchItem>(p: Prepared<T>, q: string, qWords: string[]): number {
  if (p.title === q) return 100;
  if (p.names.includes(q)) return 90;
  if (p.title.startsWith(q)) return 80;
  if (p.names.some((n) => n.startsWith(q))) return 70;
  if (p.names.some((n) => ` ${n}`.includes(` ${q}`))) return 60; // a word in the name starts with it
  if (p.names.some((n) => n.includes(q))) return 50;
  const haystack = ` ${p.all}`;
  if (qWords.every((w) => haystack.includes(` ${w}`))) {
    // Every word starts a word somewhere. Count how many land in the name itself.
    const inName = qWords.filter((w) => p.nameWords.some((n) => n.startsWith(w))).length;
    return 20 + 10 * (inName / qWords.length);
  }
  return 0;
}

/** Items matching the search, best first. Ties keep the order the items were given in. */
export function search<T extends SearchItem>(index: SearchIndex<T>, query: string, limit = 50): SearchHit<T>[] {
  const q = normalize(query.slice(0, MAX_QUERY));
  if (!q) return [];
  const qWords = words(q);
  const hits: SearchHit<T>[] = [];
  for (const p of index.items) {
    const s = score(p, q, qWords);
    if (s > 0) hits.push({ item: p.item, score: s });
  }
  return hits.sort((a, b) => b.score - a.score).slice(0, limit);
}

/** How many letters may differ for a word of this length to count as a close spelling. */
function allowedTypos(length: number): number {
  if (length <= 3) return 0;
  if (length <= 5) return 1;
  if (length <= 9) return 2;
  return 3;
}

/** Edit distance (insert, delete, change, or swap two neighboring letters), stopping early past `max`. */
export function distance(a: string, b: string, max: number): number {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prev2: number[] = [];
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    let rowMin = i;
    for (let j = 1; j <= b.length; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      let d = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d = Math.min(d, prev2[j - 2] + 1);
      cur.push(d);
      rowMin = Math.min(rowMin, d);
    }
    if (rowMin > max) return max + 1;
    prev2 = prev;
    prev = cur;
  }
  return prev[b.length];
}

/**
 * Names spelled close to the search, for when nothing matches. Each word of the search must be
 * close to some word of the item's names (or the whole search close to a whole name), so
 * "nazereth" finds Nazareth but "xyz" finds nothing.
 */
export function closeMatches<T extends SearchItem>(index: SearchIndex<T>, query: string, limit = 8): SearchHit<T>[] {
  const q = normalize(query.slice(0, MAX_QUERY));
  const qWords = words(q).filter((w) => allowedTypos(w.length) > 0);
  if (qWords.length === 0) return [];
  const hits: SearchHit<T>[] = [];
  for (const p of index.items) {
    // The whole search against each whole name, for names typed as one word ("bethsaida" vs "beth saida").
    const qJoined = q.replace(/ /g, '');
    const whole = Math.min(...p.names.map((n) => distance(qJoined, n.replace(/ /g, ''), allowedTypos(qJoined.length))));
    let total = whole <= allowedTypos(qJoined.length) ? whole : Infinity;
    if (total === Infinity) {
      let sum = 0;
      for (const w of qWords) {
        const max = allowedTypos(w.length);
        let best = max + 1;
        for (const n of p.nameWords) {
          best = Math.min(best, distance(w, n, max));
          if (best === 0) break;
        }
        if (best > max) { sum = Infinity; break; }
        sum += best;
      }
      total = sum;
    }
    if (total !== Infinity) hits.push({ item: p.item, score: -total });
  }
  return hits.sort((a, b) => b.score - a.score).slice(0, limit);
}
