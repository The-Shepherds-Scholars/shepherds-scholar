import { useEffect, useRef } from 'react';
import { Link, Outlet, useLocation, useNavigationType } from 'react-router-dom';
import NavBar from './NavBar';
import { themeFor } from '../theme';
import { startAnalytics, trackPageView } from '../lib/analytics';

// Where the reader had scrolled on each page they've visited, keyed by history entry, so Back
// (the browser's, or BackLink's) returns them to the same spot instead of the top.
const scrollByEntry = new Map<string, number>();

// Wraps every page: shared nav, page colors, footer. Sets the theme as CSS variables on
// <html> so links, buttons, and ScholarDefinition all follow the route's saint palette.
export default function AppShell() {
  const { pathname, key } = useLocation();
  const navType = useNavigationType();
  const lastPath = useRef(pathname);
  const theme = themeFor(pathname);

  // Count visits and clicks (no personal data; see lib/analytics.ts).
  useEffect(() => startAnalytics(), []);
  useEffect(() => trackPageView(pathname), [pathname]);

  useEffect(() => {
    const root = document.documentElement.style;
    root.setProperty('--accent', theme.accent);
    root.setProperty('--ground', theme.ground);
    root.setProperty('--sdef-accent', theme.accent);
  }, [theme]);

  // Remember this page's scroll position as the reader scrolls.
  useEffect(() => {
    const save = () => scrollByEntry.set(key, window.scrollY);
    window.addEventListener('scroll', save, { passive: true });
    return () => window.removeEventListener('scroll', save);
  }, [key]);

  // A new page starts at the top. Going back (or forward) returns to where the reader was. The
  // page may still be loading its data, so keep trying for a moment until it's tall enough.
  // 'instant' because the site's smooth scrolling would otherwise slide there slowly.
  // Typing in Search or picking a place on the map only changes the ?query, so that stays put.
  useEffect(() => {
    const samePage = lastPath.current === pathname;
    lastPath.current = pathname;
    const saved = navType === 'POP' ? scrollByEntry.get(key) : undefined;
    if (saved === undefined) {
      if (!samePage) window.scrollTo({ top: 0, behavior: 'instant' });
      return;
    }
    let frame = 0;
    let tries = 0;
    const restore = () => {
      const fits = document.documentElement.scrollHeight - window.innerHeight >= saved;
      window.scrollTo({ top: saved, behavior: 'instant' });
      if (!fits && ++tries < 60) frame = requestAnimationFrame(restore);
    };
    restore();
    return () => cancelAnimationFrame(frame);
  }, [key, navType]);

  return (
    <>
      <NavBar />
      <Outlet />
      <footer style={{ borderTop: '1px solid var(--line)' }}>
        <div style={{ maxWidth: 1120, margin: '0 auto', padding: '28px 24px', display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: 12, fontSize: 15, color: 'var(--muted)' }}>
          <span>The Shepherd’s Scholar. Free, ad-free, and a work in progress.</span>
          {/* API.Bible Starter plan: a visible citation and link to api.bible on every page. */}
          <span>
            Scripture text provided by <a href="https://api.bible">API.Bible</a>.{' '}
            <Link to="/sources">Bible copyrights</Link>
          </span>
          <Link to="/contact">Contact</Link>
        </div>
      </footer>
    </>
  );
}
