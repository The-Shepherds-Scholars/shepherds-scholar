import { useState } from 'react';
import { Link } from 'react-router-dom';
import ScholarDefinition from './ScholarDefinition';
import GlossaryText from './GlossaryText';
import { PassageText } from '../features/scripture/PassageText';
import { AUTHENTICITY, type EvidenceRole } from '../lib/artifacts';
import type { EvidenceArtifact, EvidenceSource, PassageRef } from '../lib/people';

// Pieces shared by the person and event pages: the evidence from outside the Bible (finds and
// ancient writers), the verses that name someone, and an artwork with its credit.
// Each piece of evidence says plainly how it bears on the person or statement, so a find that only
// gives background is never mistaken for proof.

/** How a piece of evidence bears on a person or statement. */
export const ROLE: Record<EvidenceRole, string> = {
  states: 'States it directly',
  supports: 'Supports it',
  contextualizes: 'Gives background',
  discusses: 'Mentions it',
  challenges: 'Challenges it',
};

export function RoleTag({ role }: { role: EvidenceRole }) {
  const strong = role === 'states' || role === 'supports';
  return (
    <span className="small-note" style={{ fontWeight: strong ? 700 : 500, color: strong ? 'var(--accent)' : 'var(--muted)' }}>
      {ROLE[role]}
    </span>
  );
}

/** Finds from archaeology, each linking to its place on the map. */
export function ArtifactEvidence({ items }: { items: EvidenceArtifact[] }) {
  return (
    <ul style={list}>
      {items.map((a) => {
        const photo = a.image_url && a.image_license && a.image_source_url;
        return (
          <li key={a.slug} style={{ ...item, display: 'grid', gridTemplateColumns: photo ? '84px 1fr' : '1fr', gap: 14 }}>
            {photo && (
              <img src={a.image_url!} alt={a.name} loading="lazy"
                   style={{ width: 84, height: 84, objectFit: 'cover', borderRadius: 6, background: '#f3efe8' }} />
            )}
            <div>
              <RoleTag role={a.evidence_role} />
              <Link to={`/map?artifact=${encodeURIComponent(a.slug)}`} style={{ display: 'block', fontWeight: 600 }}>{a.name}</Link>
              <span className="small-note" style={{ display: 'block' }}>
                Archaeological find{a.date_label ? ` · ${a.date_label}` : ''} ·{' '}
                <ScholarDefinition term={AUTHENTICITY[a.authenticity].term}>{AUTHENTICITY[a.authenticity].label}</ScholarDefinition>
              </span>
              {a.annotation && <p style={note}><GlossaryText text={a.annotation} /></p>}
              {photo && (
                <span className="small-note" style={{ display: 'block', marginTop: 4 }}>
                  Photo{a.image_credit ? `: ${a.image_credit}` : ''} · {a.image_license} ·{' '}
                  <a href={a.image_source_url!} target="_blank" rel="noreferrer">source</a>
                </span>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}

/** Ancient writers, each linking to a free translation. */
export function SourceEvidence({ items }: { items: EvidenceSource[] }) {
  return (
    <ul style={list}>
      {items.map((s) => (
        <li key={`${s.title}:${s.locator}`} style={item}>
          <RoleTag role={s.evidence_role} />
          <span style={{ display: 'block', fontWeight: 600 }}>
            {s.author && <>{s.author}, </>}
            {s.url ? <a href={s.url} target="_blank" rel="noreferrer"><cite>{s.title}</cite></a> : <cite>{s.title}</cite>}
            {s.locator && <span style={{ fontWeight: 400 }}> {s.locator}</span>}
          </span>
          <span className="small-note" style={{ display: 'block' }}>
            <ScholarDefinition term="ancientText">Ancient writer</ScholarDefinition>
            {s.original_date_label ? ` · written ${s.original_date_label}` : ''}
            {s.license ? ` · ${s.license}` : ''}
          </span>
          {s.annotation && <p style={note}><GlossaryText text={s.annotation} /></p>}
        </li>
      ))}
    </ul>
  );
}

/** Verse references that open in the Douay-Rheims, as on the map. */
export function PassageLinks({ passages, total, first = 10 }: { passages: PassageRef[]; total?: number; first?: number }) {
  const [open, setOpen] = useState<string | null>(null);
  const [all, setAll] = useState(false);
  const shown = all ? passages : passages.slice(0, first);
  const more = (total ?? passages.length) - passages.length;
  return (
    <div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0 14px' }}>
        {shown.map((p) => (
          <button key={p.id} type="button" aria-expanded={open === p.id} onClick={() => setOpen(open === p.id ? null : p.id)} style={refButton}>
            {p.reference}
          </button>
        ))}
      </div>
      {passages.length > first && (
        <button type="button" onClick={() => setAll(!all)} style={{ ...refButton, fontSize: 15, color: 'var(--muted)' }}>
          {all ? 'Show fewer' : `Show all ${passages.length} passages`}
        </button>
      )}
      {all && more > 0 && (
        <p className="small-note" style={{ margin: '6px 0 0' }}>
          The Bible names them in {more === 1 ? '1 more verse' : `${more} more verses`} not listed here.
        </p>
      )}
      {open && (
        <div style={{ marginTop: 12, borderTop: '1px solid var(--line)', paddingTop: 12 }}>
          <PassageText passageId={open} />
        </div>
      )}
    </div>
  );
}

/** An artwork of a person, always labeled as such and credited. */
export function Artwork({ name, url, license, credit, sourceUrl }: {
  name: string; url: string; license: string; credit: string | null; sourceUrl: string;
}) {
  return (
    <figure style={{ margin: 0 }}>
      <img src={url} alt={`An artwork showing ${name}`} loading="lazy"
           style={{ display: 'block', width: '100%', maxHeight: 340, objectFit: 'contain', background: '#f3efe8', borderRadius: 8 }} />
      <figcaption className="small-note" style={{ marginTop: 6 }}>
        <ScholarDefinition term="artwork">Artwork</ScholarDefinition>, not evidence or a true likeness.{' '}
        {credit ? `By ${credit}` : 'Artist unknown'} · {license} · <a href={sourceUrl} target="_blank" rel="noreferrer">source</a>
      </figcaption>
    </figure>
  );
}

export const subhead = { margin: '0 0 10px', fontSize: 16, fontFamily: 'var(--font-body)', fontWeight: 700, color: 'var(--muted)' } as const;
const list = { listStyle: 'none', margin: 0, padding: 0, display: 'grid', gap: 12 } as const;
const item = { borderLeft: '3px solid #b08a3e', paddingLeft: 12 } as const;
const note = { margin: '4px 0 0', fontSize: 16 } as const;
const refButton = {
  font: 'inherit', fontSize: 16, padding: '4px 0', background: 'none', border: 0, cursor: 'pointer',
  color: 'var(--accent)', textDecoration: 'underline', textUnderlineOffset: 3,
} as const;
