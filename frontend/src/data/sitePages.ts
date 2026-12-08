// The site's pages, for Search. Each lists the words someone might type to find it: its topics,
// and the names and terms that appear on it. A page that isn't built yet is marked comingSoon, so
// Search can label it "Coming soon".
//
// Add a page here when you add its route in App.tsx.

export interface SitePage {
  path: string;
  title: string;
  description: string;
  keywords: string[];
  comingSoon?: boolean;
}

export const SITE_PAGES: SitePage[] = [
  {
    path: '/map', title: 'Then and now map',
    description: 'Every place named in the Bible on a Roman-era map and today’s, with archaeological finds.',
    keywords: ['map', 'places', 'holy land', 'roman era', 'archaeology', 'artifacts', 'finds', 'spread of the faith', 'geography'],
  },
  {
    path: '/readings', title: 'Daily readings',
    description: 'The day’s Mass readings, with a link to read them in full at the USCCB.',
    keywords: ['readings', 'daily', 'today', 'gospel', 'psalm', 'first reading', 'second reading', 'lectionary', 'usccb', 'scripture'],
  },
  {
    path: '/books', title: 'Books of the Bible',
    description: 'All 73 books of the Catholic Bible, with their chapters, people, and events.',
    keywords: ['books', 'bible', 'old testament', 'new testament', 'deuterocanonical', 'canon', 'read the bible', 'chapters'],
  },
  {
    path: '/mass', title: 'A beginner’s guide to Mass',
    description: 'What to expect at Mass, its four parts, and the prayers step by step.',
    keywords: ['mass', 'liturgy', 'introductory rites', 'liturgy of the word', 'liturgy of the eucharist', 'concluding rites', 'eucharist', 'communion', 'prayers', 'church', 'first time'],
  },
  {
    path: '/miracles', title: 'Miracles',
    description: 'St. Carlo Acutis’s Eucharistic miracles, by country, each linked to his site.',
    keywords: ['miracles', 'eucharistic miracle', 'healing', 'canonization', 'carlo acutis', 'science', 'investigation', 'lanciano', 'bolsena', 'sokolka', 'buenos aires', 'miraculous communion'],
  },
  {
    path: '/angels', title: 'Angels and demons',
    description: 'What Scripture says, what the Church teaches, and what history records about angels and demons.',
    keywords: ['angels', 'demons', 'archangels', 'michael', 'gabriel', 'raphael', 'temptation', 'obsession', 'oppression', 'infestation', 'possession', 'exorcism', 'devil', 'satan'],
  },
  {
    path: '/parish', title: 'Support a parish',
    description: 'Find a Catholic church near you to support. This site takes no donations.',
    keywords: ['parish', 'church near me', 'donate', 'donation', 'support', 'charity', 'church finder'],
  },
  {
    path: '/sources', title: 'Sources and APIs',
    description: 'Where the site’s data comes from, Bible translations, and how each is credited.',
    keywords: ['sources', 'apis', 'credits', 'bible translations', 'nlt', 'gnt', 'douay-rheims', 'wikidata', 'openbible', 'license', 'citations'],
  },
  {
    path: '/about', title: 'About me',
    description: 'Who built the site and why.',
    keywords: ['about', 'author', 'lupe', 'who made this'],
  },
  {
    path: '/contact', title: 'Contact',
    description: 'Send a question, a correction, or a source suggestion.',
    keywords: ['contact', 'email', 'question', 'correction', 'feedback', 'suggestion'],
  },
  {
    path: '/timeline', title: 'Timeline', comingSoon: true,
    description: 'Eras and events in order, from the Patriarchs to the early Church.',
    keywords: ['timeline', 'events', 'eras', 'history', 'patriarchs', 'early church', 'dates'],
  },
];
