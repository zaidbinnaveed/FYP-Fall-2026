import { ArrowRight, Microscope, Moon, Sun } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router';
import { useAssistant } from '../assistant/context';
import { useAuth } from '../auth/context';
import { SiteFooter } from '../components/SiteFooter';
import { Account } from '../components/Layout';
import { useReducedMotion } from '../components/useReducedMotion';
import { mockupMode } from '../mockupMode';
import { paths } from '../navigation';
import { strings } from '../strings';
import { InkSculpture } from '../vendor/ink-orbit/InkSculpture';
import { MockScreening } from './MockScreening';
import { ScreeningScreen } from './ScreeningScreen';
import './ink-orbit-page.css';
import './model-workspace.css';

function Brackets() {
  return (
    <>
      <span className="nf-c nf-c-tl" aria-hidden="true" />
      <span className="nf-c nf-c-tr" aria-hidden="true" />
      <span className="nf-c nf-c-bl" aria-hidden="true" />
      <span className="nf-c nf-c-br" aria-hidden="true" />
    </>
  );
}

export function ModelPage() {
  const reduced = useReducedMotion();
  const { setOpen } = useAssistant();
  const { user } = useAuth();
  const [dark, setDark] = useState(false);
  const [seed, setSeed] = useState(90210);
  const heading = mockupMode ? 'Explore a sample screening' : strings.screening.heading;
  const headingSplit = heading.indexOf(' an ');

  return (
    <div className="nf-root" data-theme={dark ? 'dark' : 'light'}>
      <title>{heading + ' | ' + strings.appName}</title>
      <a className="skip-link" href="#main">
        {strings.skipToContent}
      </a>
      <div className="nf-shell">
        <header className="nf-nav">
          <div className="nf-frame">
            <Brackets />
            <nav className="nf-navbar" aria-label={strings.primaryNavLabel}>
              <Link className="nf-brand" to="/" aria-label="OSCC Health Intelligence home">
                <Microscope size={19} aria-hidden="true" />
                <span>OSCC Health Intelligence</span>
              </Link>
              <div className="nf-links">
                <Link className="nf-link" to="/">
                  Home
                </Link>
                <Link className="nf-link" to={paths.research}>
                  Research &amp; Insights
                </Link>
                <Link className="nf-link" to={paths.hospitals}>
                  Find Care
                </Link>
              </div>
              <div className="nf-nav-end">
                <button
                  type="button"
                  className="nf-btn nf-btn-ghost nf-theme-button"
                  aria-label={dark ? 'Switch to light theme' : 'Switch to dark theme'}
                  onClick={() => setDark((previous) => !previous)}
                >
                  {dark ? (
                    <Sun size={16} aria-hidden="true" />
                  ) : (
                    <Moon size={16} aria-hidden="true" />
                  )}
                </button>
                {!mockupMode && (
                  <button
                    type="button"
                    className="nf-btn nf-btn-ghost"
                    onClick={() => setOpen(true)}
                  >
                    Aster
                  </button>
                )}
              </div>
            </nav>
          </div>
        </header>
        <main id="main" tabIndex={-1} className="nf-main">
          <section className="nf-sec nf-hero" aria-labelledby="model-title">
            <div className="nf-hero-copy">
              <div className="nf-band">
                <h1 className="nf-h1" id="model-title">
                  {headingSplit < 0 ? (
                    heading
                  ) : (
                    <>
                      {heading.slice(0, headingSplit)}{' '}
                      <span className="nf-h1-acc">{heading.slice(headingSplit + 1)}</span>
                    </>
                  )}
                </h1>
              </div>
              <div className="nf-hero-body">
                <p className="nf-lede">
                  {mockupMode
                    ? 'See how the app displays example results.'
                    : strings.screening.lead}
                  {!mockupMode && ' Use H&E tissue images only. Mouth photographs are unsupported.'}
                </p>
                <div className="nf-hero-ctas">
                  <a className="nf-btn nf-btn-dark" href="#screening-workspace">
                    Go to image upload{' '}
                    <ArrowRight className="nf-arr" size={15} aria-hidden="true" />
                  </a>
                  <span className="nf-frame nf-frame-hover">
                    <Brackets />
                    <Link className="nf-btn nf-btn-ghost" to={paths.research}>
                      Research results
                    </Link>
                  </span>
                </div>
                <p className="nf-model-note" role="note">
                  {strings.demoBanner}
                </p>
              </div>
            </div>
            <div className="nf-art">
              <div className="nf-ticks" aria-hidden="true">
                <span>OSCC</span>
                <span>INK ORBIT · 3D</span>
              </div>
              <InkSculpture
                seed={seed}
                colors={
                  dark ? { ink: '#ececec', bg: '#121212' } : { ink: '#141414', bg: '#fbfbfb' }
                }
                reduced={reduced}
                onReforge={() => setSeed((previous) => previous + 1)}
              />
              <span className="nf-art-hint" aria-hidden="true">
                DRAG TO ROTATE
              </span>
              <span className="nf-art-seed" aria-hidden="true">
                {seed}
              </span>
            </div>
          </section>
          <section
            id="screening-workspace"
            className="nf-sec nf-sec-pad nf-workspace"
            aria-label="Screening workspace"
          >
            {user && <Account />}
            {mockupMode ? <MockScreening /> : <ScreeningScreen />}
          </section>
        </main>
        <SiteFooter />
      </div>
    </div>
  );
}
