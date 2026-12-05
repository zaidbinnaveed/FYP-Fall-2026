import { mockupMode } from '../mockupMode';
import { useQuery } from '@tanstack/react-query';
import {
  BadgeCheck,
  Clock,
  EyeOff,
  Info,
  Lightbulb,
  MapPin,
  ScanSearch,
  ShieldCheck,
  Upload,
  type LucideIcon,
} from 'lucide-react';
import { type CSSProperties } from 'react';
import { Link } from 'react-router';
import { api } from '../api';
import { request } from '../api/http';
import { useAssistant } from '../assistant/context';
import { SiteFooter } from '../components/SiteFooter';
import {
  availabilityMessage,
  comingSoon,
  platformServices,
  upcoming,
  type LiveServices,
} from '../features';
import { navItems, paths } from '../navigation';
import { strings } from '../strings';
import { CairnNav, Pill, Vista } from '../vendor/cairn/Cairn';
import { EMBER, useReducedMotion } from '../vendor/cairn/motion';
import { copy } from './copy';
import './landing.css';
import { ResultsSection } from './ResultsSection';

const STEP_ICONS: LucideIcon[] = [Upload, ScanSearch, Lightbulb, MapPin];
const SAFETY_ICONS: LucideIcon[] = [EyeOff, MapPin, ShieldCheck];

function Hero({ reduced }: { reduced: boolean }) {
  const h = copy.hero;
  return (
    <section id="top" className="cnl-hero" aria-labelledby="hero-title">
      <div className="cnl-hero-copy">
        <p className="cnl-badge">
          <span className="cnl-badge-dot" aria-hidden="true" />
          <span>{copy.prototypeLine}</span>
        </p>
        <h1 id="hero-title" className="cnl-title">
          {h.titleLines.map((line) => (
            <span key={line} className="cnl-line">
              <span className="cnl-line-in">{line}</span>{' '}
            </span>
          ))}
        </h1>
        <p className="cnl-sub">
          {mockupMode
            ? 'Explore oral cancer screening research, see sample results, and find healthcare facilities.'
            : h.subtitle}
        </p>
        <div className="cnl-hero-cta">
          <Pill
            label={mockupMode ? 'Explore Sample Screening' : h.primary.label}
            to={h.primary.href}
            size="lg"
            reduced={reduced}
          />
          <Pill
            label={h.secondary.label}
            to={h.secondary.href}
            size="lg"
            tone="ghost"
            reduced={reduced}
          />
        </div>
      </div>
      <figure className="editorial-hero-art">
        <img
          src="/oscc-editorial.webp"
          alt="Illustration of a microscope and an H&E slide in a research laboratory"
          fetchPriority="high"
        />
      </figure>
    </section>
  );
}

function HowItWorks() {
  const h = copy.how;
  return (
    <section id="how" className="ln-section" aria-labelledby="how-title" tabIndex={-1} data-sec="">
      <div className="cnl-sec-head">
        <p className="cnl-kicker">{h.kicker}</p>
        <h2 id="how-title" className="cnl-h2">
          {h.title}
        </h2>
        <p className="cnl-sec-text">{h.text}</p>
      </div>
      <ol className="ln-steps">
        {h.steps.map((step, k) => {
          const Icon = STEP_ICONS[k] ?? Info;
          return (
            <li key={step.title} className="ln-step">
              <span className="ln-step-top">
                <span className="ln-step-num" aria-hidden="true">
                  {String(k + 1).padStart(2, '0')}
                </span>
                <span className="ln-step-icon" aria-hidden="true">
                  <Icon size={20} />
                </span>
              </span>
              <h3>
                <span className="cnl-sr">{`Step ${k + 1}: `}</span>
                {step.title}
              </h3>
              <p>{step.text}</p>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

function Features() {
  const { setOpen } = useAssistant();
  const services = useQuery({
    queryKey: ['services'],
    enabled: !mockupMode,
    queryFn: () => request<LiveServices>('/services'),
    retry: false,
  });
  const f = copy.features;
  return (
    <section
      id="features"
      className="ln-section"
      aria-labelledby="features-title"
      tabIndex={-1}
      data-sec=""
    >
      <div className="cnl-sec-head">
        <h2 id="features-title" className="cnl-h2">
          {f.title}
        </h2>
      </div>
      <div className="ln-features">
        <div className="ln-feature-col">
          <h3 className="ln-feature-heading">
            <BadgeCheck aria-hidden="true" size={18} />
            {f.nowHeading}
          </h3>
          <ul>
            {platformServices
              .filter((item) => !mockupMode || item.id !== 'aster')
              .map((item, index) => (
                <li key={item.id} className="ln-feature">
                  {index < 3 && <div className="editorial-feature-art" aria-hidden="true" />}
                  <h4>
                    {item.path ? (
                      <Link to={item.path}>
                        {mockupMode && item.path === paths.screening
                          ? 'Sample Screening'
                          : item.label}
                      </Link>
                    ) : (
                      <button
                        className="btn btn--secondary btn--sm"
                        type="button"
                        onClick={() => setOpen(true)}
                      >
                        {item.label}
                      </button>
                    )}
                  </h4>
                  <p>
                    {mockupMode && item.path === paths.screening
                      ? 'Explore example results without uploading an image.'
                      : item.description}
                  </p>
                  {item.dependency && !mockupMode && (
                    <p className="small muted">{availabilityMessage(item, services.data)}</p>
                  )}
                </li>
              ))}
          </ul>
        </div>
        <div className="ln-feature-col ln-feature-col--next">
          <h3 className="ln-feature-heading">
            <Clock aria-hidden="true" size={18} />
            {f.nextHeading}
          </h3>
          <ul>
            {upcoming.map((item) => (
              <li key={item.path} className="ln-feature">
                <span className="ln-badge-next">
                  <Clock aria-hidden="true" size={12} />
                  {comingSoon}
                </span>
                <h4>
                  <Link to={item.path}>{item.label}</Link>
                </h4>
                <p>{item.description}</p>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

function Safety() {
  const s = copy.safety;
  return (
    <section
      id="safety"
      className="ln-section"
      aria-labelledby="safety-title"
      tabIndex={-1}
      data-sec=""
    >
      <div className="cnl-sec-head">
        <p className="cnl-kicker">{s.kicker}</p>
        <h2 id="safety-title" className="cnl-h2">
          {s.title}
        </h2>
      </div>
      <div className="ln-disclaimer" role="note" aria-labelledby="disclaimer-title">
        <Info aria-hidden="true" size={22} />
        <div>
          <h3 id="disclaimer-title">{s.disclaimerHeading}</h3>
          <p>{strings.disclaimer}</p>
        </div>
      </div>
      <ul className="ln-safety">
        {s.points.map((point, k) => {
          const Icon = SAFETY_ICONS[k] ?? Info;
          return (
            <li key={point.title} className="ln-safety-item">
              <span className="ln-step-icon" aria-hidden="true">
                <Icon size={20} />
              </span>
              <h3>{point.title}</h3>
              <p>{point.text}</p>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function CallToAction({ reduced }: { reduced: boolean }) {
  const c = copy.cta;
  return (
    <section className="cnl-cta" aria-labelledby="cta-title">
      <Vista className="cnl-cta-vista is-night" tones={EMBER.night}>
        <div className="cnl-cta-in">
          <p className="cnl-kicker">{c.kicker}</p>
          <h2 id="cta-title" className="cnl-h2">
            {c.titleLines.map((line) => (
              <span key={line} className="ln-block">
                {line}{' '}
              </span>
            ))}
          </h2>
          <p className="cnl-sec-text">
            {mockupMode
              ? 'Select an example to see how the screening workflow explains a result.'
              : c.text}
          </p>
          <div className="cnl-hero-cta">
            <Pill
              label={mockupMode ? 'Explore Sample Screening' : c.primary.label}
              to={c.primary.href}
              size="lg"
              tone="light"
              reduced={reduced}
            />
            <Pill
              label={mockupMode ? 'Contact Us' : c.secondary.label}
              to={mockupMode ? paths.contact : c.secondary.href}
              size="lg"
              tone="glass"
              reduced={reduced}
            />
          </div>
          <ul className="cnl-assure">
            <li>
              <ShieldCheck aria-hidden="true" size={14} />
              {copy.prototypeLine}
            </li>
          </ul>
        </div>
      </Vista>
    </section>
  );
}

export function LandingPage() {
  const reduced = useReducedMotion();
  const benchmark = useQuery({ queryKey: ['benchmark'], queryFn: () => api.getBenchmark() });
  const context = useQuery({
    queryKey: ['report-context'],
    queryFn: () => api.getReportContext(),
  });
  const vars = {
    '--cnl-day': '#f7f4ec',
    '--cnl-accent': '#dce7c8',
    '--cnl-accent-ink': '#23351e',
  } as CSSProperties;

  return (
    <div className="cnl-root ln-root ln-editorial" style={vars}>
      <CairnNav
        brand={copy.brand}
        homeLabel={copy.homeLabel}
        links={navItems
          .filter((item) => item.path !== paths.home)
          .map((item) => ({ label: item.label, href: item.path }))}
        login={mockupMode ? { label: 'Find Care', href: paths.hospitals } : copy.nav.login}
        action={
          mockupMode
            ? { label: 'Explore Samples', href: paths.screening }
            : { label: 'Sign up', href: paths.register }
        }
        menuLabels={{
          open: copy.nav.open,
          close: copy.nav.close,
          nav: copy.nav.label,
          sheet: copy.nav.sheet,
        }}
        reduced={reduced}
      />
      <main>
        <Hero reduced={reduced} />
        <Features />
        <ResultsSection benchmark={benchmark.data} context={context.data} />
        {!mockupMode && <HowItWorks />}
        <Safety />
        <CallToAction reduced={reduced} />
      </main>
      <SiteFooter />
    </div>
  );
}
