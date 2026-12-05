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
import { useRef, type CSSProperties } from 'react';
import { Link } from 'react-router';
import { api } from '../api';
import { strings } from '../strings';
import { CairnNav, Mark, Pill, Vista } from '../vendor/cairn/Cairn';
import { EMBER, useCairnMotion, useReducedMotion } from '../vendor/cairn/motion';
import { copy } from './copy';
import './landing.css';
import { ResultsSection } from './ResultsSection';

const STEP_ICONS: LucideIcon[] = [Upload, ScanSearch, Lightbulb, MapPin];
const SAFETY_ICONS: LucideIcon[] = [EyeOff, MapPin, ShieldCheck];

function initials(name: string): string {
  const parts = name
    .replace(/^Miss\s+/, '')
    .split(/\s+/)
    .filter(Boolean);
  const first = parts[0]?.[0] ?? '';
  const last = parts.length > 1 ? (parts[parts.length - 1]?.[0] ?? '') : '';
  return (first + last).toUpperCase();
}

function Hero({ reduced }: { reduced: boolean }) {
  const h = copy.hero;
  return (
    <section id="top" className="cnl-hero" aria-labelledby="hero-title">
      <div className="cnl-hero-copy">
        <p className="cnl-badge" data-intro="">
          <span className="cnl-badge-dot" aria-hidden="true" />
          <span>{copy.prototypeLine}</span>
        </p>
        <h1 id="hero-title" className="cnl-title">
          {h.titleLines.map((line) => (
            <span key={line} className="cnl-line">
              <span className="cnl-line-in" data-line="">
                {line}
              </span>{' '}
            </span>
          ))}
        </h1>
        <p className="cnl-sub" data-intro="">
          {h.subtitle}
        </p>
        <div className="cnl-hero-cta" data-intro="">
          <Pill label={h.primary.label} to={h.primary.href} size="lg" reduced={reduced} />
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
            <li key={step.title} className="ln-step" data-reveal="">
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
        <p className="cnl-kicker">{f.kicker}</p>
        <h2 id="features-title" className="cnl-h2">
          {f.title}
        </h2>
      </div>
      <div className="ln-features">
        <div className="ln-feature-col" data-reveal="">
          <h3 className="ln-feature-heading">
            <BadgeCheck aria-hidden="true" size={18} />
            {f.nowHeading}
          </h3>
          <ul>
            {f.now.map((item, index) => (
              <li key={item.title} className="ln-feature">
                {index < 3 && <div className="editorial-feature-art" aria-hidden="true" />}
                <h4>{item.title}</h4>
                <p>{item.text}</p>
              </li>
            ))}
          </ul>
        </div>
        <div className="ln-feature-col ln-feature-col--next" data-reveal="">
          <h3 className="ln-feature-heading">
            <Clock aria-hidden="true" size={18} />
            {f.nextHeading}
          </h3>
          <ul>
            {f.next.map((item) => (
              <li key={item.title} className="ln-feature">
                <span className="ln-badge-next">
                  <Clock aria-hidden="true" size={12} />
                  {f.nextBadge}
                </span>
                <h4>{item.title}</h4>
                <p>{item.text}</p>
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
      <div className="ln-disclaimer" role="note" aria-labelledby="disclaimer-title" data-reveal="">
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
            <li key={point.title} className="ln-safety-item" data-reveal="">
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

function Person({ name, role }: { name: string; role: string }) {
  return (
    <li className="ln-person" data-reveal="">
      <span className="ln-avatar" aria-hidden="true">
        {initials(name)}
      </span>
      <span>
        <span className="ln-person-name">{name}</span>
        <span className="ln-person-role">{role}</span>
      </span>
    </li>
  );
}

function Team() {
  const t = copy.team;
  return (
    <section
      id="team"
      className="ln-section"
      aria-labelledby="team-title"
      tabIndex={-1}
      data-sec=""
    >
      <div className="cnl-sec-head">
        <p className="cnl-kicker">{t.kicker}</p>
        <h2 id="team-title" className="cnl-h2">
          {t.title}
        </h2>
        <p className="cnl-sec-text">{t.text}</p>
      </div>
      <div className="ln-team">
        <div>
          <h3 className="ln-team-heading">{t.studentsHeading}</h3>
          <ul className="ln-people">
            {t.students.map((name) => (
              <Person key={name} name={name} role={`${t.studentRole} · ${t.institution}`} />
            ))}
          </ul>
        </div>
        <div>
          <h3 className="ln-team-heading">{t.supervisorsHeading}</h3>
          <ul className="ln-people">
            {t.supervisors.map((p) => (
              <Person key={p.name} name={p.name} role={`${p.role} · ${t.institution}`} />
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

function CallToAction({ reduced }: { reduced: boolean }) {
  const c = copy.cta;
  return (
    <section className="cnl-cta" aria-labelledby="cta-title">
      <Vista className="cnl-cta-vista is-night" tones={EMBER.night}>
        <div className="cnl-cta-in">
          <p className="cnl-kicker" data-reveal="">
            {c.kicker}
          </p>
          <h2 id="cta-title" className="cnl-h2" data-reveal="">
            {c.titleLines.map((line) => (
              <span key={line} className="ln-block">
                {line}{' '}
              </span>
            ))}
          </h2>
          <p className="cnl-sec-text" data-reveal="">
            {c.text}
          </p>
          <div className="cnl-hero-cta" data-reveal="">
            <Pill
              label={c.primary.label}
              to={c.primary.href}
              size="lg"
              tone="light"
              reduced={reduced}
            />
            <Pill
              label={c.secondary.label}
              to={c.secondary.href}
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

function Footer() {
  const f = copy.footer;
  return (
    <footer className="cnl-foot">
      <div className="cnl-foot-top">
        <div className="cnl-foot-brand">
          <Link className="cnl-brand" to="/" aria-label={copy.homeLabel}>
            <Mark />
            <span>{copy.brand}</span>
          </Link>
          <p>{f.tagline}</p>
          <p>{f.credit}</p>
        </div>
        {f.columns.map((col) => (
          <nav key={col.title} className="cnl-foot-col" aria-labelledby={`foot-${col.title}`}>
            <h2 id={`foot-${col.title}`}>{col.title}</h2>
            <ul>
              {col.links.map((l) => (
                <li key={l.href}>
                  <Link to={l.href}>{l.label}</Link>
                </li>
              ))}
            </ul>
          </nav>
        ))}
      </div>
      <div className="cnl-foot-word" aria-hidden="true">
        <span data-foot-word="">{f.word}</span>
      </div>
      <div className="cnl-foot-bottom">
        <span>{copy.prototypeLine}</span>
        <span>{f.project}</span>
      </div>
    </footer>
  );
}

export function LandingPage() {
  const rootRef = useRef<HTMLDivElement | null>(null);
  const reduced = useReducedMotion();
  useCairnMotion(rootRef);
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
    <div ref={rootRef} className="cnl-root ln-root ln-editorial" style={vars}>
      <CairnNav
        brand={copy.brand}
        homeLabel={copy.homeLabel}
        links={copy.nav.links}
        login={copy.nav.login}
        action={copy.nav.action}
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
        <HowItWorks />
        <ResultsSection benchmark={benchmark.data} context={context.data} reduced={reduced} />
        <Features />
        <Safety />
        <Team />
        <CallToAction reduced={reduced} />
      </main>
      <Footer />
    </div>
  );
}
