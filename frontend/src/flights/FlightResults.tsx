import {Icon} from '../SiteChrome';
import {flightDate} from './dates';
import {cabinNames, passengerCount, type Airline, type Airport, type FlightQuery, type PricedEstimate, type SearchState} from './types';

const rupees = new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR', maximumFractionDigits: 0,
});
const rupeesWithPaise = new Intl.NumberFormat('en-IN', {style: 'currency', currency: 'INR'});

function formatAmount(amount: string) {
  const value = Number(amount);
  return Number.isInteger(value) ? rupees.format(value) : rupeesWithPaise.format(value);
}

function TripSummary({query, airports, airlines, onModify}: {
  query: FlightQuery; airports: Airport[]; airlines: Airline[]; onModify?: () => void;
}) {
  const travellers = passengerCount(query.travellers);
  const airline = airlines.find(entry => entry.id === query.airline);
  const origin = airports.find(airport => airport.code === query.origin);
  const destination = airports.find(airport => airport.code === query.destination);

  return <header className="trip-summary">
    <div className="trip-airports">
      <h2 className="trip-route" aria-label={`${query.origin} → ${query.destination}`}>
        <span>{query.origin}</span><span className="trip-connector"><Icon name={query.journey === 'round_trip' ? 'swap' : 'plane'} size={18}/></span>
        <span>{query.destination}</span>
      </h2>
      {(origin || destination) && <p className="trip-airport-names">
        <span>{origin?.name ?? query.origin}</span><span aria-hidden="true">·</span>
        <span>{destination?.name ?? query.destination}</span>
      </p>}
    </div>
    <ul className="trip-details" aria-label="Trip details">
      <li>{query.journey === 'round_trip' ? 'Round trip' : 'One way'}</li>
      <li><time dateTime={query.departure_date}>{flightDate(query.departure_date)}</time>
        {query.return_date && <> – <time dateTime={query.return_date}>{flightDate(query.return_date)}</time></>}</li>
      <li>{travellers} {travellers === 1 ? 'traveller' : 'travellers'}</li>
      <li>{cabinNames[query.cabin]}</li>
      {airline && <li>{airline.name}</li>}
    </ul>
    {onModify && <button type="button" className="outlined-button modify-search" onClick={onModify}>
      <Icon name="edit" size={16}/> Modify search
    </button>}
  </header>;
}

export function FlightResults({state, airports = [], airlines = [], retry, onModify}: {
  state: SearchState; airports?: Airport[]; airlines?: Airline[]; retry: () => void; onModify?: () => void;
}) {
  if (state.status === 'idle') return null;
  const loading = state.status === 'loading';
  const estimate = state.status === 'success' ? state.estimate : null;
  const unavailable = estimate?.estimation_method === 'unavailable';
  const message = state.status === 'error' ? state.message : estimate?.disclaimer;

  return <section className="flight-results" aria-label="Fare estimate results">
    <TripSummary query={state.query} airports={airports} airlines={airlines} onModify={loading ? undefined : onModify}/>
    {loading ? <div className="flight-status estimate-loading" role="status">
      <div className="estimate-skeleton" aria-hidden="true"><span/><span/><span/></div>
      <div><h3>Checking fare sources…</h3><p>SkyLens is looking for comparable fares for your trip.</p></div>
    </div> : state.status === 'error' || unavailable ? <div className="flight-status estimate-unavailable" role="status">
      <span className="status-icon"><Icon name="info" size={23}/></span>
      <div><h3>{unavailable ? 'Estimate unavailable' : 'Unable to show a fare estimate'}</h3><p>{message}</p></div>
      {state.status === 'error' && state.retryable && <button type="button" className="outlined-button" onClick={retry}>Try again</button>}
    </div> : estimate && <FareCard estimate={estimate}/>}
  </section>;
}

function FareCard({estimate}: {estimate: PricedEstimate}) {
  const median = formatAmount(estimate.estimated_median);
  const low = estimate.estimated_low ? formatAmount(estimate.estimated_low) : median;
  const high = estimate.estimated_high ? formatAmount(estimate.estimated_high) : median;
  const stops = estimate.stop_profile?.map(n => n === 0 ? 'Nonstop' : `${n} ${n === 1 ? 'stop' : 'stops'}`);
  const market = estimate.estimation_method === 'market_reference';

  return <div className="fare-estimate" aria-labelledby="estimate-title">
    <div className="estimate-body">
      <div className="estimate-price">
        <h3 id="estimate-title">SkyLens estimated fare</h3>
        <p className="estimate-amount">{low === high ? low : `${low} – ${high}`}</p>
        <p>Total for {estimate.passenger_count} {estimate.passenger_count === 1 ? 'traveller' : 'travellers'}</p>
        {estimate.range_kind === 'interquartile' && low !== high && <p className="estimate-median">Median {median}</p>}
      </div>
      <div className="estimate-source">
        <p className="estimate-method"><Icon name="chart" size={16}/>
          {market ? 'Market-based indicative estimate' : 'Validated historical ML estimate'}</p>
        {market && <dl className="estimate-evidence">
          <div><dt>Market sample</dt><dd>{estimate.observation_count} comparable {estimate.observation_count === 1 ? 'itinerary' : 'itineraries'}</dd></div>
          {stops && <div><dt>{stops.length === 2 ? 'Stops (out / back)' : 'Stops'}</dt><dd>{stops.join(' / ')}</dd></div>}
        </dl>}
        <p className="estimate-source-note">{estimate.disclaimer}</p>
      </div>
    </div>
    <p className="estimate-disclaimer"><Icon name="info" size={16}/> Indicative estimate. The final booking price may change.</p>
  </div>;
}
