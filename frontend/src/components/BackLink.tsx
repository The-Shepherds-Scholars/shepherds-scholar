import { Link, useLocation, useNavigate } from 'react-router-dom';

// "← Back" at the top of a detail page (a person, event, or book). It goes back one step in the
// browser's history, so the reader returns to where they were: their search, the map with the
// find still open, or another person's page. AppShell puts the scroll position back too.
//
// If the page was opened directly (a shared link, a new tab), there's nothing to go back to, so
// it links to `fallback` instead, or shows nothing if no fallback is given.
export default function BackLink({ fallback, fallbackLabel }: { fallback?: string; fallbackLabel?: string }) {
  const navigate = useNavigate();
  const { key } = useLocation();

  if (key !== 'default') {
    return (
      <button type="button" className="back-link" onClick={() => navigate(-1)} data-track="Back to previous page">
        ← Back
      </button>
    );
  }
  if (!fallback) return null;
  return <Link className="back-link" to={fallback}>← {fallbackLabel}</Link>;
}
