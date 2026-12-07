import { useQuery } from '@tanstack/react-query';
import { staticGet } from './api';
import type { Authenticity, EvidenceRole } from './artifacts';
import type { ClaimType } from '../components/ClaimLabel';
import type { GlossaryTerm } from '../data/glossary';

// People and events named in the Bible: /data/people.json, /data/events.json, and one file per
// person or event (exported weekly), else GET /api/v1/people and /api/v1/events.
// Most come from Theographic Bible Metadata (CC BY-SA 4.0), which every page credits. Imported
// events have no dates on purpose: Theographic uses a 17th-century chronology.

export type Attested = 'yes' | 'partial' | 'no' | 'unassessed';

export interface PersonSummary {
  slug: string;
  name: string;
  alternate_names: string[];
  known_for: string | null; // a short line to tell people with the same name apart
  verse_count: number;
  first_reference: string | null;
  attested_outside_scripture: Attested;
  evidence_count: number;
  data_source: 'curated' | 'theographic';
}

export interface Ref { slug: string; title: string }
export interface PassageRef { id: string; reference: string }

export interface EvidenceArtifact {
  slug: string;
  name: string;
  date_label: string | null;
  authenticity: Authenticity;
  image_url: string | null;
  image_license: string | null;
  image_credit: string | null;
  image_source_url: string | null;
  evidence_role: EvidenceRole;
  annotation: string | null;
}

export interface EvidenceSource {
  title: string;
  author: string | null;
  original_date_label: string | null;
  url: string | null;
  license: string | null;
  evidence_role: EvidenceRole;
  locator: string | null;
  annotation: string | null;
}

export interface PersonDetail extends PersonSummary {
  description: string | null; // hand-written; draft until checked
  notes_status: 'draft' | 'checked';
  catholic_encyclopedia_url: string | null; // the person's article in the Catholic Encyclopedia (1913), at New Advent
  wikidata_id: string | null;
  image_url: string | null; // an artwork, never evidence; always with license and source
  image_license: string | null;
  image_credit: string | null;
  image_source_url: string | null;
  source_url: string | null; // the person's Theographic page
  passages: PassageRef[];
  events: Ref[];
  artifacts: EvidenceArtifact[];
  sources: EvidenceSource[];
}

export interface EventSummary {
  slug: string;
  title: string;
  bible_order: number | null;
  first_reference: string | null;
  date_label: string | null;
  claim_count: number;
  data_source: 'curated' | 'theographic';
}

export interface EventClaim {
  statement: string;
  claim_type: ClaimType;
  rationale: string | null;
  sources: EvidenceSource[];
  artifacts: EvidenceArtifact[];
}

export interface EventDetail extends EventSummary {
  summary: string | null;
  date_confidence: string;
  source_url: string | null;
  passages: PassageRef[];
  people: Ref[];
  places: Ref[];
  claims: EventClaim[];
}

/** Display label and glossary entry for "attested outside Scripture". */
export const ATTESTED: Record<Attested, { label: string; term: GlossaryTerm }> = {
  yes: { label: 'Named outside the Bible', term: 'attestedYes' },
  partial: { label: 'Partly attested outside the Bible', term: 'attestedPartial' },
  no: { label: 'Not found outside the Bible', term: 'attestedNo' },
  unassessed: { label: 'Not yet checked', term: 'attestedUnassessed' },
};

const HOUR = 60 * 60 * 1000;

export function usePeople(enabled = true) {
  return useQuery({ queryKey: ['people'], queryFn: () => staticGet<PersonSummary[]>('/people'), staleTime: HOUR, enabled });
}

export function usePerson(slug: string | undefined) {
  return useQuery({ queryKey: ['person', slug], queryFn: () => staticGet<PersonDetail>(`/people/${slug}`), enabled: !!slug, staleTime: HOUR });
}

export function useEvents(enabled = true) {
  return useQuery({ queryKey: ['events'], queryFn: () => staticGet<EventSummary[]>('/events'), staleTime: HOUR, enabled });
}

export function useEvent(slug: string | undefined) {
  return useQuery({ queryKey: ['event', slug], queryFn: () => staticGet<EventDetail>(`/events/${slug}`), enabled: !!slug, staleTime: HOUR });
}
