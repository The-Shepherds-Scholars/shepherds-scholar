import PageStub from '../components/PageStub';
import ScholarDefinition from '../components/ScholarDefinition';

// Screens still to build. Each shows "Coming soon" and points (in code) to its numbered wireframe.
export const Timeline = () => (
  <PageStub
    title="Timeline"
    wireframe={2}
    intro={<>Browse eras and events in order, from the <ScholarDefinition term="patriarchs">Patriarchs</ScholarDefinition> to the early Church.</>}
    coming="Events, with honest date ranges and their sources, are being researched one at a time."
  />
);
export const Pathway = () => (
  <PageStub
    title="Guided pathway"
    wireframe={8}
    intro="A curated journey through events, one step at a time."
    coming="Guided pathways need the timeline’s events first."
  />
);
export const NotFound = () => (
  <main>
    <h1>Page not found</h1>
    <p className="lead">That page doesn’t exist. Try the menu, or head back home.</p>
  </main>
);
