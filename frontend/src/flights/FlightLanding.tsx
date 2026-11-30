import {Icon} from '../SiteChrome';

function RouteArtwork() {
  return <svg className="route-art" viewBox="0 0 490 270" fill="none" aria-hidden="true">
    <defs>
      <pattern id="navigation-grid" width="28" height="28" patternUnits="userSpaceOnUse">
        <path d="M28 0H0v28" stroke="#bed4f1" strokeOpacity=".66"/>
      </pattern>
      <radialGradient id="grid-fade">
        <stop offset=".5" stopColor="white"/>
        <stop offset="1" stopColor="white" stopOpacity="0"/>
      </radialGradient>
      <mask id="navigation-mask"><ellipse cx="245" cy="135" rx="252" ry="149" fill="url(#grid-fade)"/></mask>
    </defs>
    <g mask="url(#navigation-mask)">
      <path d="M0 0h490v270H0z" fill="url(#navigation-grid)"/>
      <g stroke="#b5cdea">
        <circle cx="343" cy="88" r="64"/><circle cx="343" cy="88" r="94"/>
        <path d="M54 174c58-59 120-70 195-55s112 2 166-47M84 217c91-9 164 16 247-10 43-13 70-38 96-65" strokeDasharray="3 6"/>
      </g>
    </g>
    <path d="M79 201C157 67 241 31 397 73" stroke="#1769e0" strokeWidth="2.2" strokeDasharray="3 7" strokeLinecap="round"/>
    <circle cx="79" cy="201" r="15" fill="#deecff"/><circle cx="79" cy="201" r="5.5" fill="#fff" stroke="#1769e0" strokeWidth="2"/>
    <circle cx="397" cy="73" r="16" fill="#deecff"/><circle cx="397" cy="73" r="5.5" fill="#1769e0" stroke="white" strokeWidth="2"/>
    <g transform="translate(232 67) rotate(30)">
      <circle r="20" fill="white" stroke="#bad4f5"/>
      <path d="M-9 0h17M0 0l-4-8M0 0l-4 8M-7 0l-3-3m3 3-3 3"
        stroke="#1769e0" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
    </g>
    <g stroke="#7fa7da" strokeLinecap="round"><path d="M338 163h10m-5-5v10M133 111h8m-4-4v8M282 216h8m-4-4v8"/></g>
  </svg>;
}

export function FlightHero() {
  return <section className="site-width flight-hero" aria-labelledby="flight-title">
    <RouteArtwork/>
    <div className="flight-hero-copy">
      <p className="flight-kicker"><Icon name="plane" size={15}/> Indian domestic flights</p>
      <h1 id="flight-title">Find your next flight.<span>See what it could cost.</span></h1>
      <p className="flight-intro">Get an indicative fare in INR for your route, travel dates and everyone travelling.</p>
    </div>
  </section>;
}

const steps = [
  {icon: 'route', title: 'Plan your journey', description: 'Choose your airports, travel dates, travellers and cabin.'},
  {icon: 'search', title: 'Check available sources', description: 'SkyLens looks for comparable market fares. An eligible model needs a verified fare target and evaluated coverage.'},
  {icon: 'chart', title: 'Read your estimate', description: 'See an indicative total for the whole party, with its source and the details behind it.'},
] as const;

export function FlightInformation() {
  return <>
    <section id="how-it-works" className="site-width how-it-works" aria-labelledby="how-heading">
      <h2 id="how-heading">How it works</h2>
      <ol className="flight-steps">
        {steps.map(({icon, title, description}) => <li key={title}>
          <span className="step-icon"><Icon name={icon} size={22}/></span>
          <h3>{title}</h3>
          <p>{description}</p>
        </li>)}
      </ol>
    </section>
    <section id="about" className="site-width flight-about" aria-labelledby="about-heading">
      <div>
        <h2 id="about-heading">About SkyLens</h2>
        <p>SkyLens helps travellers plan Indian domestic flights with indicative airfare estimates.</p>
      </div>
    </section>
  </>;
}
