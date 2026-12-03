import {Icon} from '../SiteChrome';

export function FlightHero() {
  return <section className="site-width flight-hero" aria-labelledby="flight-title">
    <div className="flight-hero-visual" aria-hidden="true">
      <img src="/flights-hero.webp" alt="" width={1536} height={1024} fetchPriority="high"/>
    </div>
    <div className="flight-hero-copy">
      <p className="flight-kicker"><Icon name="plane" size={15}/> Indian domestic flights</p>
      <h1 id="flight-title">Plan your flight.<span>Estimate your fare.</span></h1>
      <p className="flight-intro">Get an indicative fare in INR for everyone travelling.</p>
    </div>
  </section>;
}

const steps = [
  {icon: 'route', title: 'Plan your journey', description: 'Choose your airports, travel dates, travellers and cabin.'},
  {icon: 'search', title: 'Compare similar trips', description: 'SkyLens looks for fares that match your search and compares similar itineraries.'},
  {icon: 'chart', title: 'Read your estimate', description: 'See the total for your party, the fare source and how many trips were compared when available.'},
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
        <p>SkyLens is a student project on Indian airfare intelligence. The Flights page uses comparable market fares to help travellers budget for a trip.</p>
      </div>
    </section>
  </>;
}
