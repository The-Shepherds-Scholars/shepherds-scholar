import { useEffect, useState } from "react";
import ScholarDefinition from "../../components/ScholarDefinition";
import { useFums } from "./useFums";

type Verse = { chapter: number; verse: number; text: string };
type Book = {
  code: string;
  name: string;
  testament: "OT" | "NT";
  canon_status: "protocanonical" | "deuterocanonical";
  original_language: string;
  language_note: string | null;
};
type Passage = {
  reference: string;              // always includes the book, e.g. "Romans 8:31–39"
  book: Book;
  translation_reference: string | null; // e.g. "Psalm 22:1–2" when the Douay-Rheims numbers it differently
  translated_from: string | null; // e.g. "the Latin Vulgate"
  translation_code: string;
  translation_name: string;
  verses: Verse[] | null;   // local translations (Douay-Rheims)
  content: string | null;   // cached API.Bible text
  copyright: string | null;
  fums_token: string | null;
  fell_back: boolean;
  notice: string | null;
  citation: string | null;  // API.Bible short citation, e.g. "NLT © 2016 Tyndale House Foundation. All rights reserved."
};

const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

// The modern translation a reader can switch to: the New Living Translation, Catholic Edition, from
// API.Bible (code NLT). The Douay-Rheims is the default. The reader's choice is remembered in this
// browser only, so the next passage opens the same way.
const MODERN = "NLT";
const CHOICE_KEY = "passage-translation";

function savedChoice(): string | undefined {
  try {
    return localStorage.getItem(CHOICE_KEY) === MODERN ? MODERN : undefined;
  } catch {
    return undefined;
  }
}

export function PassageText({ passageId, translation }: { passageId: string; translation?: string }) {
  const [passage, setPassage] = useState<Passage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [chosen, setChosen] = useState<string | undefined>(() => translation ?? savedChoice());

  function choose(code: string | undefined) {
    setChosen(code);
    try {
      if (code) localStorage.setItem(CHOICE_KEY, code);
      else localStorage.removeItem(CHOICE_KEY);
    } catch {
      // Private browsing or blocked storage: the choice just isn't remembered.
    }
  }

  useEffect(() => {
    const q = chosen ? `?translation=${encodeURIComponent(chosen)}` : "";
    fetch(`${API}/api/v1/passages/${passageId}${q}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
      .then(setPassage)
      .catch(() => setError("This passage couldn’t be loaded. Check your connection and try again."));
  }, [passageId, chosen]);

  useFums(passage?.fums_token);

  if (error) return <p role="alert">{error}</p>;
  if (!passage) return <p aria-busy="true">Loading passage…</p>;

  const modern = chosen === MODERN;

  return (
    <figure className="passage">
      <figcaption>
        <strong>{passage.reference}</strong>
        {passage.translation_reference && (
          <span className="alt-ref"> (numbered {passage.translation_reference} in this translation)</span>
        )}
      </figcaption>
      <p className="book-origin">{describeBook(passage.book)}</p>
      <p style={{ margin: "6px 0 10px" }}>
        <button type="button" className="button button--outline" aria-pressed={modern}
                onClick={() => choose(modern ? undefined : MODERN)}
                data-track={modern ? "Passage: back to Douay-Rheims" : "Passage: read in modern English"}
                style={{ fontSize: 15, padding: "0 14px", minHeight: 44 }}>
          {modern ? "Back to the Douay-Rheims" : "Read in modern English"}
        </button>{" "}
        <span className="small-note">
          {modern
            ? <>Showing the <ScholarDefinition term="nltCatholic">New Living Translation, Catholic Edition</ScholarDefinition>.</>
            : <>Showing the <ScholarDefinition term="douayRheims">Douay-Rheims</ScholarDefinition>.</>}
        </span>
      </p>
      {passage.notice && <p className="passage-notice">{passage.notice}</p>}
      {passage.verses ? (
        <blockquote>
          {passage.verses.map((v) => (
            <span key={`${v.chapter}:${v.verse}`}>
              <sup>{v.verse}</sup> {v.text}{" "}
            </span>
          ))}
        </blockquote>
      ) : (
        // Plain text from API.Bible (content-type=text); rendered as text, never as HTML.
        <blockquote style={{ whiteSpace: "pre-line" }}>{passage.content}</blockquote>
      )}
      <p className="translation-origin">
        {passage.translation_name}
        {passage.translated_from ? `, translated from ${passage.translated_from}` : ""}
      </p>
      {/* API.Bible requires the copyright line beside every passage it supplies. */}
      {passage.copyright && <small className="copyright">{passage.copyright}</small>}
      {passage.citation && (
        <small className="copyright" style={{ display: "block" }}>
          {passage.citation} Full notice on the <a href="/sources">Sources page</a>. Provided by{" "}
          <a href="https://api.bible">API.Bible</a>.
        </small>
      )}
    </figure>
  );
}

/**
 * "Romans is in the New Testament. Written in Greek."
 * "Tobit is a deuterocanonical book of the Old Testament, found in Catholic Bibles.
 *  Written in Aramaic or Hebrew. Survives mainly in Greek; ..."
 */
function describeBook(book: Book): string {
  const testament = book.testament === "NT" ? "New Testament" : "Old Testament";
  const where = book.canon_status === "deuterocanonical"
    ? `${book.name} is a deuterocanonical book of the ${testament}, found in Catholic Bibles.`
    : `${book.name} is in the ${testament}.`;
  const note = book.language_note ? ` ${book.language_note}` : "";
  return `${where} Written in ${book.original_language}.${note}`;
}
