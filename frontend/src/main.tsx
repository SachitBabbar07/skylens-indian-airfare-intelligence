import {useEffect, useRef, useState} from 'react';
import {api} from './api';
import {Icon, SiteFooter, SiteHeader} from './SiteChrome';
import {FlightHero, FlightInformation} from './flights/FlightLanding';
import {FlightSearchForm} from './flights/FlightSearchForm';
import {FlightResults} from './flights/FlightResults';
import {useFlightSearch} from './flights/useFlightSearch';
import type {Airport, SearchCapabilities} from './flights/types';
import './design.css';
import './flights/flights.css';

export default function FlightApp() {
  const [airports, setAirports] = useState<Airport[]>([]);
  const [capabilities, setCapabilities] = useState<SearchCapabilities | null>(null);
  const [loadError, setLoadError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const airlines = capabilities?.airlines ?? [];
  const {state, search, clear, retry} = useFlightSearch();
  const searchArea = useRef<HTMLDivElement>(null);
  const resultsArea = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (state.status === 'loading') {
      resultsArea.current?.focus({preventScroll: true});
      resultsArea.current?.scrollIntoView({block: 'nearest'});
    }
  }, [state.status]);

  function modifySearch() {
    searchArea.current?.focus({preventScroll: true});
    searchArea.current?.scrollIntoView({block: 'start'});
  }

  useEffect(() => {
    const request = new AbortController();
    const signal = AbortSignal.any([request.signal, AbortSignal.timeout(15_000)]);
    setLoadError('');
    void Promise.allSettled([
      api<{airports: Airport[]}>('/flights/airports', undefined, signal),
      api<SearchCapabilities>('/flights/capabilities', undefined, signal),
    ]).then(([directory, sources]) => {
      if (request.signal.aborted) return;
      if (directory.status === 'fulfilled') setAirports(directory.value.airports);
      if (sources.status === 'fulfilled') setCapabilities(sources.value);
      if (directory.status === 'rejected' || sources.status === 'rejected') {
        setLoadError(directory.status === 'rejected' ? 'The airport directory could not load.' : 'Fare source status could not load.');
      }
    });
    return () => request.abort();
  }, [attempt]);

  return <div className="flight-app">
    <a className="site-skip" href="#flight-search">Skip to flight search</a>
    <SiteHeader page="flights"/>
    <main>
      <div className="flight-masthead">
        <FlightHero/>
        <div className="site-width" id="flight-search" tabIndex={-1} ref={searchArea}>
          <FlightSearchForm airports={airports} airlines={airlines} busy={state.status === 'loading'}
            onSearch={query => void search(query)} onEdit={clear}/>
          {loadError && <div className="flight-status directory-status" role="status">
            <Icon name="info"/><p>{loadError}</p>
            <button className="outlined-button" type="button" onClick={() => setAttempt(value => value + 1)}>Retry connection</button>
          </div>}
        </div>
      </div>
      <div className="site-width" id="flight-results" aria-live="polite" tabIndex={-1} ref={resultsArea}>
        <FlightResults state={state} airports={airports} airlines={airlines} retry={retry} onModify={modifySearch}/>
      </div>
      <FlightInformation/>
    </main>
    <SiteFooter hideResearch/>
  </div>;
}
