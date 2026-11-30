import type {ReactNode} from 'react';

const iconPaths = {
  arrow: <path d="M4 12h15m-6-6 6 6-6 6"/>,
  external: <path d="M6 18 18 6M8 6h10v10"/>,
  swap: <path d="M3 8h17l-4-4M21 16H4l4 4"/>,
  chevron: <path d="m7 10 5 5 5-5"/>,
  plane: <path d="M22 2 9.5 14.5M22 2l-4 20-5-9-9-5 18-6Z"/>,
  route: <><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="6" r="2.5"/>
    <path d="M8.5 18H16a3 3 0 0 0 0-6H8a3 3 0 0 1 0-6h7.5"/></>,
  search: <><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/></>,
  chart: <><path d="M4 4v16h16M9 15l4-4 3 2 4-5"/><path d="M16 8h4v4"/></>,
  edit: <><path d="m14.5 5.5 4 4M4 20l1-5L16 4a2.8 2.8 0 0 1 4 4L9 19l-5 1Z"/></>,
  info: <><circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/></>,
} satisfies Record<string, ReactNode>;

export function Icon({name, size = 20, className}: {name: keyof typeof iconPaths; size?: number; className?: string}) {
  return <svg className={className} width={size} height={size} viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {iconPaths[name]}
  </svg>;
}

export function Brand() {
  return <a className="site-brand" href="/" aria-label="SkyLens home">
    <img src="/skylens-mark.svg" width="36" height="36" alt=""/>
    <span>Sky<span className="brand-accent">Lens</span></span>
  </a>;
}

export function SiteHeader({page}: {page: 'flights' | 'research'}) {
  return <header className="site-header">
    <div className="site-width site-header-inner">
      <Brand/>
      <nav className="site-nav" aria-label="Main navigation">
        <a href="/" aria-current={page === 'flights' ? 'page' : undefined}>Flights</a>
        <a className="site-nav-detail" href="/#how-it-works">How it works</a>
        <a className="site-nav-detail" href="/#about">About</a>
      </nav>
      {page === 'research' && <a className="site-research-link" href="/research.html" aria-current="page">
        Research <Icon name="external" size={15}/>
      </a>}
    </div>
  </header>;
}

export function SiteFooter({hideResearch = false}: {hideResearch?: boolean}) {
  return <footer className="site-footer">
    <div className="site-width site-footer-inner">
      <div><Brand/><p>Airfare intelligence for Indian domestic travel.</p></div>
      <nav aria-label="Footer navigation">
        <a href="/">Flights</a><a href="/#how-it-works">How it works</a><a href="/#about">About</a>
        {!hideResearch && <a href="/research.html">Research</a>}
      </nav>
      <p className="footer-disclaimer">Fare estimates are indicative. The final booking price may change.</p>
    </div>
  </footer>;
}
