import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { ChevronsLeftRight } from 'lucide-react';
import Skeleton from './Skeleton';
import { placeLabel, type Candidate, type PlaceSummary } from '../lib/places';
import { countByPlace, groupBySpot, onMap, type Artifact } from '../lib/artifacts';

// The swipe map from wireframe 4 / design concept page 3: one Leaflet map with two tile layers.
// Today's map (OpenStreetMap) fills the map; the Roman-era map (DARE) sits on top and is clipped to
// the left of the divider. The divider's handle is a role="slider" that works with arrow keys.
//
// Tiles:
//   - DARE, Digital Atlas of the Roman Empire (Johan Åhlfeldt, University of Gothenburg). Zoom 0–11.
//     Credited on the map. License to confirm before launch (CC BY 4.0 per the most recent notice).
//   - OpenStreetMap. Usage policy: https://operations.osmfoundation.org/policies/tiles/

const DARE_URL = 'https://dh.gu.se/tiles/imperium/{z}/{x}/{y}.png';
const OSM_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
const ATTRIBUTION =
  'Roman era: <a href="https://dh.gu.se/dare/">DARE</a>, Johan Åhlfeldt · ' +
  'Today: &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
const MAX_ZOOM = 11; // the Roman-era tiles stop at zoom 11
const HOLY_LAND: L.LatLngBoundsExpression = [[31.3, 34.6], [33.2, 35.9]];

interface Props {
  places: PlaceSummary[];
  selected: string | null;
  candidates: Candidate[]; // candidates of the selected place, if any
  onSelect: (slug: string) => void;
  // Archaeological finds. A find that belongs to a place in the Bible is joined to that place's dot
  // (a gold dot, and the place panel lists it). Only finds with no Bible place get a diamond.
  finds?: Artifact[];
  selectedFind?: string | null;
  onSelectFind?: (slug: string) => void;
}

export default function MapCompare({ places, selected, candidates, onSelect, finds = NO_FINDS, selectedFind = null, onSelectFind }: Props) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const mapEl = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const roman = useRef<L.TileLayer | null>(null);
  const placeLayer = useRef<L.LayerGroup | null>(null);
  const candidateLayer = useRef<L.LayerGroup | null>(null);
  const findLayer = useRef<L.LayerGroup | null>(null);
  const spreadLayer = useRef<L.LayerGroup | null>(null);
  const pctRef = useRef(0.6);
  const [pct, setPct] = useState(0.6);
  const [loaded, setLoaded] = useState(false);
  const dragging = useRef(false);

  // Keep the latest onSelect in a ref, so markers don't need rebuilding when the parent re-renders.
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;
  const onSelectFindRef = useRef(onSelectFind);
  onSelectFindRef.current = onSelectFind;
  const markers = useRef(new Map<string, L.CircleMarker>());
  const selectedRef = useRef<string | null>(null);

  // How many finds each place has, for the gold dot and the tooltip. Kept in a ref too, so the
  // restyle effect below reads the latest counts.
  const findCounts = useMemo(() => countByPlace(finds), [finds]);
  const findCountsRef = useRef(findCounts);
  findCountsRef.current = findCounts;

  // Create the map once. Markers are drawn on a canvas, which keeps 1,300+ dots fast.
  useEffect(() => {
    if (!mapEl.current || map.current) return;
    const m = L.map(mapEl.current, {
      maxZoom: MAX_ZOOM, minZoom: 4, scrollWheelZoom: false, zoomSnap: 0.5, zoomControl: false, preferCanvas: true,
    });
    // Zoom buttons bottom-left, so they don't cover the "Roman era" label.
    L.control.zoom({ position: 'bottomleft' }).addTo(m);
    m.fitBounds(HOLY_LAND);
    L.tileLayer(OSM_URL, { maxZoom: MAX_ZOOM, zIndex: 1, attribution: ATTRIBUTION }).addTo(m);
    const r = L.tileLayer(DARE_URL, { maxZoom: MAX_ZOOM, maxNativeZoom: 11, zIndex: 2 });
    r.once('load', () => setLoaded(true));
    r.addTo(m);
    roman.current = r;
    placeLayer.current = L.layerGroup().addTo(m);
    candidateLayer.current = L.layerGroup().addTo(m);
    findLayer.current = L.layerGroup().addTo(m);
    // Finds from the faith's later spread live in their own pane, clipped to the "today" side of
    // the divider, so they never appear on the Roman-era map.
    m.createPane(SPREAD_PANE).style.zIndex = '640';
    spreadLayer.current = L.layerGroup().addTo(m);
    m.on('move zoom resize', () => clip(m, r, pctRef.current));
    map.current = m;
    clip(m, r, pctRef.current);
    return () => {
      m.remove();
      map.current = null;
    };
  }, []);

  // Re-clip when the divider moves.
  useEffect(() => {
    pctRef.current = pct;
    if (map.current && roman.current) clip(map.current, roman.current, pct);
  }, [pct]);

  // One dot per place with coordinates. Featured places are larger; clicking any dot selects it.
  useEffect(() => {
    const layer = placeLayer.current;
    if (!layer) return;
    layer.clearLayers();
    markers.current.clear();
    for (const p of places) {
      if (p.latitude === null || p.longitude === null) continue;
      const n = findCounts.get(p.slug) ?? 0;
      const marker = L.circleMarker([p.latitude, p.longitude], markerStyle(p, p.slug === selectedRef.current, n > 0))
        .bindTooltip(n > 0 ? `${placeLabel(p)} · ${n === 1 ? '1 find' : `${n} finds`}` : placeLabel(p))
        .on('click', () => onSelectRef.current(p.slug))
        .addTo(layer);
      markers.current.set(p.slug, marker);
    }
    // Places with finds sit above plain dots, and the selected place above both.
    for (const slug of findCounts.keys()) markers.current.get(slug)?.bringToFront();
    const sel = selectedRef.current && markers.current.get(selectedRef.current);
    if (sel) sel.bringToFront();
  }, [places, findCounts]);

  // Restyle only the previously selected and newly selected dots.
  useEffect(() => {
    const prev = selectedRef.current;
    selectedRef.current = selected;
    const bySlug = new Map(places.map((p) => [p.slug, p]));
    if (prev && prev !== selected) {
      const p = bySlug.get(prev);
      if (p) markers.current.get(prev)?.setStyle(markerStyle(p, false, findCountsRef.current.has(prev)));
    }
    if (selected) {
      const p = bySlug.get(selected);
      const marker = markers.current.get(selected);
      if (p && marker) marker.setStyle(markerStyle(p, true, findCountsRef.current.has(selected))).bringToFront();
    }
  }, [selected, places]);

  // Candidate sites for a disputed place, drawn as stars.
  useEffect(() => {
    const layer = candidateLayer.current;
    if (!layer) return;
    layer.clearLayers();
    for (const c of candidates) {
      L.marker([c.latitude, c.longitude], { icon: STAR_ICON, keyboard: false })
        .bindTooltip(c.label)
        .addTo(layer);
    }
  }, [candidates]);

  // Focus the map on the selected place: fly to its dot, or fit its candidate sites.
  const candidateKey = candidates.map((c) => `${c.latitude},${c.longitude}`).join('|');
  useEffect(() => {
    const m = map.current;
    if (!m || !selected) return;
    const p = places.find((x) => x.slug === selected);
    const points: L.LatLngTuple[] = candidates.map((c): L.LatLngTuple => [c.latitude, c.longitude]);
    if (p && p.latitude !== null && p.longitude !== null) points.push([p.latitude, p.longitude]);
    // Visitors who ask for reduced motion get an instant jump instead of a flight.
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (points.length > 1) {
      const bounds = L.latLngBounds(points);
      if (reduce) m.fitBounds(bounds, { padding: [48, 48], maxZoom: 10 });
      else m.flyToBounds(bounds, { padding: [48, 48], maxZoom: 10, duration: 0.8 });
    } else if (points.length === 1) {
      if (reduce) m.setView(points[0], focusZoom(p?.place_type));
      else m.flyTo(points[0], focusZoom(p?.place_type), { duration: 0.8 });
    }
    // candidateKey stands in for candidates, whose array identity changes on every load.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected, candidateKey, places]);

  // Finds with no Bible place: one diamond per find spot. Finds at the same spot share a marker; clicking
  // it opens the first, and the panel lists the others. Built from the data alone, so any new
  // artifact (hand-picked or imported) appears with no code change.
  const groups = useMemo(() => groupBySpot(finds.filter((a) => !a.place_slug && a.context !== 'spread')), [finds]);
  useEffect(() => {
    const layer = findLayer.current;
    if (!layer) return;
    layer.clearLayers();
    for (const g of groups) {
      const on = g.items.some((a) => a.slug === selectedFind);
      const names = g.items.map((a) => a.name).join(', ');
      const label = g.items.length > 1 ? `${g.items.length} finds: ${names}` : `Find: ${names}`;
      // A second click on a shared marker moves to the next find there.
      const open = () => {
        const i = g.items.findIndex((a) => a.slug === selectedFind);
        onSelectFindRef.current?.(g.items[(i + 1) % g.items.length].slug);
      };
      L.marker([g.latitude, g.longitude], { icon: findIcon(on, g.items.length), title: label, alt: label, zIndexOffset: on ? 1000 : 500, riseOnHover: true })
        .bindTooltip(label)
        .on('click', open)
        // Leaflet makes markers focusable but doesn't turn Enter into a click, so do it here.
        .on('keypress', (e: L.LeafletKeyboardEvent) => {
          if (e.originalEvent.key === 'Enter' || e.originalEvent.key === ' ') {
            e.originalEvent.preventDefault();
            open();
          }
        })
        .addTo(layer);
    }
  }, [groups, selectedFind]);

  // Finds from the faith's later spread: a teal cross, on the "today" side only (see clip()).
  const spread = useMemo(() => finds.filter((a) => a.context === 'spread' && onMap(a)), [finds]);
  useEffect(() => {
    const layer = spreadLayer.current;
    if (!layer) return;
    layer.clearLayers();
    for (const a of spread) {
      if (a.latitude === null || a.longitude === null) continue;
      const label = `Spread of the faith: ${a.name}`;
      const open = () => onSelectFindRef.current?.(a.slug);
      L.marker([a.latitude, a.longitude], {
        icon: spreadIcon(a.slug === selectedFind), pane: SPREAD_PANE, title: label, alt: label, riseOnHover: true,
      })
        .bindTooltip(label)
        .on('click', open)
        .on('keypress', (e: L.LeafletKeyboardEvent) => {
          if (e.originalEvent.key === 'Enter' || e.originalEvent.key === ' ') {
            e.originalEvent.preventDefault();
            open();
          }
        })
        .addTo(layer);
    }
  }, [spread, selectedFind]);

  // Focus the map on the selected find.
  useEffect(() => {
    const m = map.current;
    if (!m || !selectedFind) return;
    const a = finds.find((x) => x.slug === selectedFind);
    // A find joined to a place is focused through that place's dot instead.
    if (!a || a.place_slug || a.latitude === null || a.longitude === null) return;
    const point: L.LatLngTuple = [a.latitude, a.longitude];
    const zoom = a.context === 'spread' ? 7 : 10;
    // A find from the faith's spread shows only right of the divider: once the map arrives, move
    // the divider left of it if it is hidden on the Roman-era side.
    const reveal = () => {
      if (a.context !== 'spread') return;
      const x = m.latLngToContainerPoint(point).x;
      const width = m.getSize().x;
      if (x < pctRef.current * width + 30) setPct(Math.max(0.05, (x - 60) / width));
    };
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (reduce) {
      m.setView(point, zoom);
      reveal();
    } else {
      m.once('moveend', reveal);
      m.flyTo(point, zoom, { duration: 0.8 });
    }
  }, [selectedFind, finds]);

  function pctFromClientX(clientX: number) {
    const rect = wrapRef.current!.getBoundingClientRect();
    return Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
  }

  function onPointerDown(e: PointerEvent<HTMLDivElement>) {
    dragging.current = true;
    e.currentTarget.setPointerCapture(e.pointerId);
    setPct(pctFromClientX(e.clientX));
  }
  function onPointerMove(e: PointerEvent<HTMLDivElement>) {
    if (dragging.current) setPct(pctFromClientX(e.clientX));
  }
  function onPointerUp() {
    dragging.current = false;
  }
  function onKeyDown(e: KeyboardEvent<HTMLDivElement>) {
    const step = e.shiftKey ? 0.2 : 0.05;
    const next =
      e.key === 'ArrowLeft' || e.key === 'ArrowDown' ? pct - step
      : e.key === 'ArrowRight' || e.key === 'ArrowUp' ? pct + step
      : e.key === 'Home' ? 0
      : e.key === 'End' ? 1
      : null;
    if (next === null) return;
    e.preventDefault();
    setPct(Math.min(1, Math.max(0, next)));
  }

  return (
    <div
      ref={wrapRef}
      style={{
        position: 'relative', isolation: 'isolate', borderRadius: 12, overflow: 'hidden',
        border: '1px solid var(--line)', height: 'clamp(380px, 60vh, 540px)', background: '#cdb58a',
      }}
    >
      <div ref={mapEl} role="region" aria-label="Map of the Holy Land, Roman era and today" style={{ position: 'absolute', inset: 0 }} />

      {!loaded && (
        <div style={{ position: 'absolute', inset: 0, zIndex: 900 }} aria-hidden="true">
          <Skeleton height="100%" radius={0} delayMs={0} />
        </div>
      )}

      <span style={{ ...badge, left: 10, background: '#3b2a1e', color: '#f3e6cf' }}>Roman era</span>
      <span style={{ ...badge, right: 10, background: '#fff', color: '#1c1b22' }}>Today</span>

      {/* Divider line and handle. Only the handle takes pointer input, so the map still pans elsewhere. */}
      <div
        aria-hidden="true"
        style={{ position: 'absolute', top: 0, bottom: 0, left: `${pct * 100}%`, width: 3, marginLeft: -1.5, background: '#fff', boxShadow: '0 0 0 1px rgba(0,0,0,0.15)', zIndex: 950, pointerEvents: 'none' }}
      />
      <div
        role="slider"
        tabIndex={0}
        aria-label="Compare the Roman-era map with today’s"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(pct * 100)}
        aria-valuetext={`${Math.round(pct * 100)}% Roman era`}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
        onKeyDown={onKeyDown}
        style={{
          position: 'absolute', top: '50%', left: `${pct * 100}%`, width: 44, height: 44, marginLeft: -22, marginTop: -22,
          borderRadius: '50%', background: '#fff', border: '1px solid rgba(0,0,0,0.2)', boxShadow: '0 2px 6px rgba(0,0,0,0.25)',
          display: 'grid', placeItems: 'center', cursor: 'ew-resize', zIndex: 960, touchAction: 'none', color: '#1c1b22',
        }}
      >
        <ChevronsLeftRight size={20} aria-hidden="true" />
      </div>
    </div>
  );
}

const badge = {
  position: 'absolute', top: 10, zIndex: 940, padding: '4px 10px', borderRadius: 6,
  fontFamily: 'var(--font-display)', fontSize: 14, boxShadow: '0 1px 3px rgba(0,0,0,0.2)', pointerEvents: 'none',
} as const;

const STAR_ICON = L.divIcon({
  className: '',
  iconSize: [22, 22],
  iconAnchor: [11, 11],
  html:
    '<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="11" fill="#fff" stroke="#6B1E3A" stroke-width="1.5"/>' +
    '<path d="M12 5.5l1.9 4 4.4.5-3.3 3 .9 4.3L12 15.2 8.1 17.3l.9-4.3-3.3-3 4.4-.5z" fill="#6B1E3A"/></svg>',
});

const NO_FINDS: Artifact[] = [];
const FIND_GOLD = '#d4a017'; // places with finds, and find diamonds
const SELECTED_BLUE = '#1565d8'; // the open place or find: a color no other marker uses

const SPREAD_PANE = 'spread';
const SPREAD_TEAL = '#0f766e';

/** A teal circle with a white cross: a find from the faith's spread after Bible times. */
function spreadIcon(selected: boolean): L.DivIcon {
  const size = selected ? 28 : 22;
  return L.divIcon({
    className: '',
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    html:
      `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">` +
      `<circle cx="12" cy="12" r="10.5" fill="${selected ? SELECTED_BLUE : SPREAD_TEAL}" stroke="#fff" stroke-width="2"/>` +
      `<path d="M12 6v12M7.5 10.5h9" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/></svg>`,
  });
}

/** A gold diamond for a find spot, with a count when several finds share it. */
function findIcon(selected: boolean, count: number): L.DivIcon {
  const size = selected ? 28 : 20;
  const badge = count > 1
    ? `<span style="position:absolute;top:-8px;right:-10px;min-width:16px;height:16px;padding:0 3px;border-radius:8px;background:#3b2a1e;color:#fff;font:600 11px/16px system-ui,sans-serif;text-align:center">${count}</span>`
    : '';
  return L.divIcon({
    className: '',
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    html:
      `<span style="position:relative;display:block;width:${size}px;height:${size}px">` +
      `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">` +
      `<path d="M12 1.5 22.5 12 12 22.5 1.5 12z" fill="${selected ? SELECTED_BLUE : FIND_GOLD}" stroke="#fff" stroke-width="2"/></svg>` +
      badge + '</span>',
  });
}

/**
 * Featured places get large dots; the 1,300+ imported places get small ones. A place with
 * archaeological finds is a larger gold dot, so its finds stand out without a separate marker.
 */
function markerStyle(p: PlaceSummary, selected: boolean, hasFinds = false): L.CircleMarkerOptions {
  const featured = p.featured_order !== null;
  if (selected) return { radius: 12, color: '#fff', weight: 4, fillColor: SELECTED_BLUE, fillOpacity: 1 };
  const base = featured ? 7 : 4;
  return {
    radius: hasFinds ? Math.max(base, 8) : base,
    color: '#fff',
    weight: hasFinds ? 3 : featured ? 2 : 1,
    fillColor: hasFinds ? FIND_GOLD : '#6B1E3A',
    fillOpacity: featured || selected || hasFinds ? 1 : 0.85,
  };
}

/** How far to zoom in on a place: closer for towns and sites, wider for regions and rivers. */
function focusZoom(placeType: string | undefined): number {
  return placeType === 'region' ? 8 : placeType === 'body_of_water' || placeType === 'mountain' ? 9 : 10;
}

/** Clip the Roman-era layer to the left of the divider, and finds from the faith's spread to the right. */
function clip(m: L.Map, layer: L.TileLayer, pct: number) {
  const nw = m.containerPointToLayerPoint([0, 0]);
  const se = m.containerPointToLayerPoint(m.getSize());
  const x = nw.x + (se.x - nw.x) * pct;
  const container = layer.getContainer();
  if (container) container.style.clip = `rect(${nw.y}px, ${x}px, ${se.y}px, ${nw.x}px)`;
  // The faith's later spread belongs to today's map: clip its pane to the right of the divider.
  const spread = m.getPane(SPREAD_PANE);
  if (spread) spread.style.clip = `rect(${nw.y}px, ${se.x}px, ${se.y}px, ${x}px)`;
}
