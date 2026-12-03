import { useQuery } from '@tanstack/react-query';
import { staticGet } from './api';
import type { Ref } from './people';

// The 73 books of the Catholic Bible: /data/books.json and /data/books/<slug>.json (exported
// weekly), else GET /api/v1/books.

export interface BookSummary {
  slug: string;
  code: string;
  name: string;
  other_names: string[]; // includes the Douay-Rheims names, such as "3 Kings" or "Apocalypse"
  testament: 'OT' | 'NT';
  canon_status: 'protocanonical' | 'deuterocanonical';
  description: string | null; // draft until checked
  chapter_count: number;
}

export interface BookDetail extends BookSummary {
  has_greek_additions: boolean;
  original_language: string | null;
  language_note: string | null;
  notes_status: 'draft' | 'checked';
  chapters: Array<{ number: number; passage_id: string }>;
  people: Ref[]; // the most-named people, up to 40
  people_total: number;
  events: Ref[];
}

const HOUR = 60 * 60 * 1000;

export function useBooks(enabled = true) {
  return useQuery({ queryKey: ['books'], queryFn: () => staticGet<BookSummary[]>('/books'), staleTime: HOUR, enabled });
}

export function useBook(slug: string | undefined) {
  return useQuery({ queryKey: ['book', slug], queryFn: () => staticGet<BookDetail>(`/books/${slug}`), enabled: !!slug, staleTime: HOUR });
}
