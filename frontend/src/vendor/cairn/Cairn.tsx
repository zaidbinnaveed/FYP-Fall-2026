/*
 * Adapted from "Cairn Agents Landing" by Kedhareswer Naidu (https://kedhar.pages.dev),
 * https://kedhar-components.pages.dev/#cairn-agents-landing. MIT License, see ./LICENSE.
 * Kept and modified: the cairn mark, the drawn ridgeline fallback art, the "window" (Vista), the
 * rolling magnetic pill button (now a router link with an aria-hidden duplicate label), the nav
 * that folds into a full-screen sheet under 860 px, and the count-up statistic. Removed: photos,
 * voice-agent canvas, call transcript, speech synthesis, logo marquee, testimonials, dialog.
 */
import { gsap } from 'gsap';
import { Menu, X } from 'lucide-react';
import {
  useEffect,
  useId,
  useRef,
  useState,
  type CSSProperties,
  type FocusEvent,
  type MouseEvent,
  type PointerEvent,
  type ReactNode,
} from 'react';
import { Link } from 'react-router';
import './cairn.css';
import { EMBER, ridgePath, useCountUp } from './motion';

export interface CairnLink {
  label: string;
  href: string;
}

export function Mark({ size = 22 }: { size?: number }) {
  return (
    <svg
      className="cnl-svg"
      width={size}
      height={size}
      viewBox="0 0 32 32"
      aria-hidden="true"
      fill="currentColor"
    >
      <ellipse cx="16" cy="25.6" rx="11.6" ry="4.4" />
      <ellipse cx="15" cy="16.7" rx="8" ry="3.5" />
      <ellipse cx="16.7" cy="9.5" rx="5.1" ry="2.6" />
      <ellipse cx="15.7" cy="4.3" rx="2.7" ry="1.6" />
    </svg>
  );
}

export function Ridges({ tones }: { tones: readonly string[] }) {
  const id = `cnl${useId().replace(/[^a-zA-Z0-9]/g, '')}`;
  const t = tones.length >= 6 ? tones : EMBER.ridges;
  return (
    <svg
      className="cnl-ridges"
      viewBox="0 0 1600 900"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={`${id}s`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={t[0]} />
          <stop offset="0.7" stopColor={t[1]} />
        </linearGradient>
      </defs>
      <rect width="1600" height="900" fill={`url(#${id}s)`} />
      <path d={ridgePath(3, 470, 70)} fill={t[2]} opacity="0.75" />
      <path d={ridgePath(11, 560, 80)} fill={t[3]} opacity="0.85" />
      <path d={ridgePath(23, 660, 70)} fill={t[4]} />
      <path d={ridgePath(41, 780, 60)} fill={t[5]} />
    </svg>
  );
}

export function Vista({
  tones,
  className,
  style,
  children,
}: {
  tones: readonly string[];
  className?: string;
  style?: CSSProperties;
  children?: ReactNode;
}) {
  return (
    <div className={`cnl-vista${className ? ` ${className}` : ''}`} style={style}>
      <div className="cnl-vista-media" data-vista-media="">
        <div className="cnl-vista-drift" data-vista-drift="">
          <Ridges tones={tones} />
        </div>
      </div>
      <div className="cnl-vista-shade" aria-hidden="true" />
      {children}
    </div>
  );
}

export function Pill({
  label,
  to,
  size,
  tone,
  reduced,
  onClick,
}: {
  label: string;
  to: string;
  size?: 'lg';
  tone?: 'ghost' | 'light' | 'glass';
  reduced: boolean;
  onClick?: () => void;
}) {
  const ref = useRef<HTMLAnchorElement | null>(null);
  const cls = `cnl-pill${size ? ' is-lg' : ''}${tone ? ` is-${tone}` : ''}`;
  const move = (e: PointerEvent) => {
    const el = ref.current;
    if (!el || reduced || e.pointerType !== 'mouse') return;
    const r = el.getBoundingClientRect();
    gsap.to(el, {
      x: (e.clientX - r.left - r.width / 2) * 0.22,
      y: (e.clientY - r.top - r.height / 2) * 0.3,
      duration: 0.4,
      ease: 'power3.out',
    });
  };
  const leave = () => {
    if (ref.current && !reduced) {
      gsap.to(ref.current, { x: 0, y: 0, duration: 0.7, ease: 'elastic.out(1,0.45)' });
    }
  };
  return (
    <Link
      ref={ref}
      className={cls}
      to={to}
      onClick={onClick}
      onPointerMove={move}
      onPointerLeave={leave}
    >
      <span className="cnl-roll">
        <span>{label}</span>
        <span aria-hidden="true">{label}</span>
      </span>
    </Link>
  );
}

export function CairnNav({
  brand,
  homeLabel,
  links,
  login,
  action,
  menuLabels,
  reduced,
}: {
  brand: string;
  homeLabel: string;
  links: readonly CairnLink[];
  login: CairnLink;
  action: CairnLink;
  menuLabels: { open: string; close: string; nav: string; sheet: string };
  reduced: boolean;
}) {
  const [scrolled, setScrolled] = useState(false);
  const [hidden, setHidden] = useState(false);
  const [open, setOpen] = useState(false);
  const linksRef = useRef<HTMLElement | null>(null);
  const burgerRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    let last = window.scrollY;
    const onScroll = () => {
      const y = window.scrollY;
      setScrolled(y > 8);
      if (y > 640 && y - last > 6) setHidden(true);
      else if (last - y > 6 || y < 640) setHidden(false);
      last = y;
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    window.addEventListener('keydown', onKey);
    const burger = burgerRef.current;
    return () => {
      document.body.style.overflow = previous;
      window.removeEventListener('keydown', onKey);
      if (!document.activeElement || document.activeElement === document.body) burger?.focus();
    };
  }, [open]);

  const hover = (e: PointerEvent<HTMLAnchorElement> | FocusEvent<HTMLAnchorElement>) => {
    const box = linksRef.current;
    const el = e.currentTarget;
    if (!box) return;
    box.style.setProperty('--cnl-lx', `${el.offsetLeft}px`);
    box.style.setProperty('--cnl-lw', `${el.offsetWidth}px`);
    box.style.setProperty('--cnl-lo', '1');
  };
  const out = () => linksRef.current?.style.setProperty('--cnl-lo', '0');
  const jump = (href: string, e: MouseEvent) => {
    if (!href.startsWith('#')) return;
    const target = document.getElementById(href.slice(1));
    if (!target) return;
    e.preventDefault();
    target.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
    target.focus({ preventScroll: true });
  };

  return (
    <header
      className={`cnl-nav${scrolled ? ' is-scrolled' : ''}${hidden && !open ? ' is-hidden' : ''}`}
      onFocusCapture={() => setHidden(false)}
    >
      <Link className="cnl-brand" to="/" aria-label={homeLabel}>
        <Mark />
        <span>{brand}</span>
      </Link>
      <nav className="cnl-links" ref={linksRef} aria-label={menuLabels.nav} onPointerLeave={out}>
        {links.map((l) => (
          <a
            key={l.href}
            className="cnl-link"
            href={l.href}
            onPointerEnter={hover}
            onFocus={hover}
            onBlur={out}
            onClick={(e) => jump(l.href, e)}
          >
            {l.label}
          </a>
        ))}
      </nav>
      <div className="cnl-nav-end">
        <Link className="cnl-signin" to={login.href}>
          {login.label}
        </Link>
        <Pill label={action.label} to={action.href} reduced={reduced} />
        <button
          ref={burgerRef}
          type="button"
          className="cnl-burger"
          aria-label={menuLabels.open}
          aria-expanded={open}
          onClick={() => setOpen(true)}
        >
          <Menu aria-hidden="true" size={20} />
        </button>
      </div>
      {open ? (
        <div className="cnl-sheet" role="dialog" aria-modal="true" aria-label={menuLabels.sheet}>
          <div className="cnl-sheet-top">
            <span className="cnl-brand">
              <Mark />
              <span>{brand}</span>
            </span>
            <button
              type="button"
              className="cnl-burger"
              aria-label={menuLabels.close}
              onClick={() => setOpen(false)}
              autoFocus
            >
              <X aria-hidden="true" size={20} />
            </button>
          </div>
          <nav className="cnl-sheet-links" aria-label={menuLabels.nav}>
            {links.map((l, k) => (
              <a
                key={l.href}
                href={l.href}
                style={{ animationDelay: `${60 + k * 50}ms` }}
                onClick={(e) => {
                  setOpen(false);
                  jump(l.href, e);
                }}
              >
                {l.label}
              </a>
            ))}
          </nav>
          <div className="cnl-sheet-end">
            <Pill
              label={action.label}
              to={action.href}
              size="lg"
              reduced={reduced}
              onClick={() => setOpen(false)}
            />
            <Pill
              label={login.label}
              to={login.href}
              size="lg"
              tone="ghost"
              reduced={reduced}
              onClick={() => setOpen(false)}
            />
          </div>
        </div>
      ) : null}
    </header>
  );
}

export function CountUp({
  value,
  format,
  reduced,
}: {
  value: number;
  format: (n: number) => string;
  reduced: boolean;
}) {
  const ref = useRef<HTMLSpanElement | null>(null);
  useCountUp(ref, value, format, reduced);
  return (
    <>
      <span ref={ref} aria-hidden="true">
        {format(value)}
      </span>
      <span className="cnl-sr">{format(value)}</span>
    </>
  );
}
