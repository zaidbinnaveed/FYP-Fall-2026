import {
  Check,
  Hospital,
  LogOut,
  Menu,
  Microscope,
  Pill,
  ScanSearch,
  TriangleAlert,
  Upload,
  X,
  type LucideIcon,
} from 'lucide-react';
import { useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router';
import { useAuth } from '../auth/context';
import { mockupMode } from '../mockupMode';
import { flowSteps, isFlowPath, navItems, paths } from '../navigation';
import { useToast } from './toastContext';
import { SiteFooter } from './SiteFooter';
import { strings } from '../strings';

const NAV_ICONS: Record<string, LucideIcon> = {
  [paths.screening]: Upload,
  [paths.research]: ScanSearch,
  [paths.hospitals]: Hospital,
  [paths.treatment]: Pill,
  [paths.fyp2]: Pill,
};

function FlowSteps() {
  const { pathname } = useLocation();
  if (!isFlowPath(pathname)) return null;
  const currentIndex = flowSteps.findIndex((s) => s.match(pathname));
  return (
    <nav aria-label={strings.flowLabel} className="flow">
      <ol className="flow-list">
        {flowSteps.map((step, index) => {
          const state = index === currentIndex ? 'current' : index < currentIndex ? 'done' : 'todo';
          return (
            <li key={step.key} className={`flow-step flow-step--${state}`}>
              <span className="flow-dot" aria-hidden="true">
                {state === 'done' ? <Check size={14} strokeWidth={3} /> : null}
              </span>
              <span aria-current={state === 'current' ? 'step' : undefined}>
                {index + 1}. {step.label}
              </span>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

function initials(name: string): string {
  const letters = name
    .split(/[\s@._-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '');
  return letters.join('') || '?';
}

export function Account() {
  const { user, signOut } = useAuth();
  const { show } = useToast();
  const [signingOut, setSigningOut] = useState(false);

  async function logOut() {
    setSigningOut(true);
    try {
      await signOut();
    } catch {
      show('Sign-out could not be completed. Please try again.');
    } finally {
      setSigningOut(false);
    }
  }
  if (!user) {
    return (
      <div className="account">
        <Link className="btn btn--ghost btn--sm" to={paths.login}>
          {strings.nav.login}
        </Link>
        <Link className="btn btn--primary btn--sm" to={paths.register}>
          {strings.nav.register}
        </Link>
      </div>
    );
  }
  return (
    <div className="account">
      <span className="avatar" aria-hidden="true">
        {initials(user.full_name)}
      </span>
      {user.role === 'admin' && <Link to={paths.admin}>Administration</Link>}
      <span className="account-name">{strings.signedInAs(user.full_name)}</span>
      <button
        type="button"
        className="btn btn--ghost btn--sm"
        disabled={signingOut}
        onClick={() => void logOut()}
      >
        <LogOut aria-hidden="true" size={16} />
        {strings.logOut}
      </button>
    </div>
  );
}

function NavGroup({ group, onNavigate }: { group: 'patient' | 'admin'; onNavigate: () => void }) {
  return (
    <ul className={`nav-group nav-group--${group}`}>
      {navItems
        .filter((item) => item.group === group)
        .map((item) => {
          const Icon = NAV_ICONS[item.path];
          return (
            <li key={item.path}>
              <NavLink to={item.path} className="nav-link" onClick={onNavigate}>
                {Icon && <Icon aria-hidden="true" size={18} />}
                <span>{item.label}</span>
              </NavLink>
            </li>
          );
        })}
    </ul>
  );
}

export function Layout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();

  return (
    <div
      className={
        pathname === paths.hospitals ? 'editorial-app editorial-app--care' : 'editorial-app'
      }
    >
      <a className="skip-link" href="#main">
        {strings.skipToContent}
      </a>
      <header className="site-header">
        <div className="demo-banner">
          <div className="container demo-banner-inner">
            <TriangleAlert aria-hidden="true" size={15} className="demo-banner-icon" />
            <p role="note" className="demo-banner-text">
              {strings.demoBanner}
            </p>
            <span className="demo-banner-detail">{strings.bannerDetail}</span>
          </div>
        </div>
        <div className="header-bar">
          <div className="container header-inner">
            <Link to={paths.home} className="brand" onClick={() => setMenuOpen(false)}>
              <span className="brand-mark" aria-hidden="true">
                <Microscope size={20} />
              </span>
              <span className="brand-name">{strings.appName}</span>
            </Link>
            <button
              type="button"
              className="icon-button menu-toggle"
              aria-expanded={menuOpen}
              aria-controls="site-menu"
              aria-label={menuOpen ? strings.menuClose : strings.menuOpen}
              onClick={() => setMenuOpen((open) => !open)}
            >
              {menuOpen ? (
                <X aria-hidden="true" size={22} />
              ) : (
                <Menu aria-hidden="true" size={22} />
              )}
            </button>
            <div id="site-menu" className={menuOpen ? 'site-menu site-menu--open' : 'site-menu'}>
              <nav aria-label={strings.primaryNavLabel} className="primary-nav">
                <NavGroup group="patient" onNavigate={() => setMenuOpen(false)} />
              </nav>
              {!mockupMode && <Account />}
            </div>
          </div>
        </div>
      </header>
      <div className="container page">
        <FlowSteps />
        <main id="main" tabIndex={-1}>
          <Outlet />
        </main>
      </div>
      <SiteFooter />
    </div>
  );
}
