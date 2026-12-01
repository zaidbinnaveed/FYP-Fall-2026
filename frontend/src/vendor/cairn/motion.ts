/*
 * Adapted from "Cairn Agents Landing" by Kedhareswer Naidu (https://kedhar.pages.dev),
 * https://kedhar-components.pages.dev/#cairn-agents-landing. MIT License, see ./LICENSE.
 * Kept: the ember palette, the seeded ridgeline art, the reduced-motion hook and the scroll
 * choreography (masked headline rise, hero window opening to full bleed, windows opening out of a
 * smaller frame, reveal on scroll). Every effect is skipped under prefers-reduced-motion and in
 * environments without matchMedia (tests).
 */
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { useEffect, useLayoutEffect, useState, type RefObject } from 'react';

export const EMBER = {
  bg: '#f8f5f0',
  accent: '#d9480f',
  accentInk: '#a63a0c',
  ridges: ['#f2c8a0', '#f6e2c8', '#d59b86', '#b9767a', '#8a5868', '#4f3646'],
  night: ['#1b1220', '#3a2232', '#4f3646', '#3a2734', '#261a24', '#140d13'],
} as const;

let registered = false;

export function motionAvailable(): boolean {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function';
}

export function registerMotion(): boolean {
  if (!motionAvailable()) return false;
  if (!registered) {
    gsap.registerPlugin(ScrollTrigger);
    registered = true;
  }
  return true;
}

export function useReducedMotion(): boolean {
  const [reduced, setReduced] = useState(() =>
    motionAvailable() ? window.matchMedia('(prefers-reduced-motion: reduce)').matches : true,
  );
  useEffect(() => {
    if (!motionAvailable()) return;
    const query = window.matchMedia('(prefers-reduced-motion: reduce)');
    const update = () => setReduced(query.matches);
    query.addEventListener('change', update);
    return () => query.removeEventListener('change', update);
  }, []);
  return reduced;
}

export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function ridgePath(seed: number, base: number, amp: number, w = 1600, h = 900): string {
  const rnd = mulberry32(seed);
  const ph = rnd() * 6.283;
  const n = 40;
  let d = `M0 ${h}`;
  for (let i = 0; i <= n; i++) {
    const x = (i / n) * w;
    const y =
      base -
      amp *
        (0.55 * Math.sin(i * 0.33 + ph) +
          0.3 * Math.sin(i * 0.91 + ph * 2) +
          0.15 * (rnd() * 2 - 1));
    d += ` L${x.toFixed(1)} ${y.toFixed(1)}`;
  }
  return `${d} L${w} ${h} Z`;
}

function absTop(el: HTMLElement): number {
  let y = 0;
  let node: HTMLElement | null = el;
  while (node) {
    y += node.offsetTop;
    node = node.offsetParent as HTMLElement | null;
  }
  return y;
}

export function useCairnMotion(rootRef: RefObject<HTMLElement | null>): void {
  useLayoutEffect(() => {
    const root = rootRef.current;
    if (!root || !registerMotion()) return;
    const ctx = gsap.context(() => {
      const mm = gsap.matchMedia();
      mm.add('(prefers-reduced-motion: no-preference)', () => {
        const q = gsap.utils.selector(root);
        const intro = gsap.timeline({ defaults: { ease: 'expo.out' } });
        intro
          .from(q('.cnl-nav'), {
            y: -24,
            autoAlpha: 0,
            duration: 1,
            clearProps: 'transform,opacity,visibility',
          })
          .from(q('[data-line]'), { yPercent: 115, rotate: 2.5, duration: 1.3, stagger: 0.1 }, 0.1)
          .from(
            q('.cnl-hero-copy [data-intro]'),
            { y: 18, autoAlpha: 0, duration: 1.1, stagger: 0.08 },
            0.3,
          )
          .from(q('[data-hero-stage]'), { y: 110, autoAlpha: 0, scale: 0.94, duration: 1.6 }, 0.35);

        const hero = root.querySelector<HTMLElement>('.cnl-hero-vista');
        if (!hero) return;
        const scrub = {
          start: 0,
          end: () => Math.max(220, absTop(hero) - window.innerHeight * 0.08),
          scrub: 0.6,
        };
        gsap.to(hero, { '--cnl-in': '0px', '--cnl-r': '0px', ease: 'none', scrollTrigger: scrub });
        gsap.fromTo(
          hero.querySelector('[data-vista-media]'),
          { scale: 1.16 },
          { scale: 1, ease: 'none', scrollTrigger: scrub },
        );
        const drift = hero.querySelector('[data-vista-drift]');
        if (!drift) return;
        const xTo = gsap.quickTo(drift, 'x', { duration: 1.2, ease: 'power3.out' });
        const yTo = gsap.quickTo(drift, 'y', { duration: 1.2, ease: 'power3.out' });
        const move = (e: PointerEvent) => {
          if (e.pointerType !== 'mouse') return;
          const box = hero.getBoundingClientRect();
          xTo(((e.clientX - box.left) / box.width - 0.5) * -26);
          yTo(((e.clientY - box.top) / box.height - 0.5) * -16);
        };
        hero.addEventListener('pointermove', move);
        return () => hero.removeEventListener('pointermove', move);
      });
      mm.add('(prefers-reduced-motion: no-preference)', () => {
        root.querySelectorAll<HTMLElement>('.cnl-vista:not(.cnl-hero-vista)').forEach((v) => {
          gsap.fromTo(
            v,
            { clipPath: 'inset(10% 8% 10% 8% round 40px)' },
            {
              clipPath: 'inset(0% 0% 0% 0% round 14px)',
              ease: 'none',
              scrollTrigger: { trigger: v, start: 'top 96%', end: 'top 30%', scrub: 0.5 },
            },
          );
          gsap.fromTo(
            v.querySelector('[data-vista-media]'),
            { yPercent: -6 },
            {
              yPercent: 6,
              ease: 'none',
              scrollTrigger: { trigger: v, start: 'top bottom', end: 'bottom top', scrub: true },
            },
          );
        });
        const items = Array.from(root.querySelectorAll<HTMLElement>('[data-reveal]'));
        gsap.set(items, { autoAlpha: 0, y: 28 });
        ScrollTrigger.batch(items, {
          start: 'top 92%',
          once: true,
          onEnter: (batch) =>
            gsap.to(batch, {
              autoAlpha: 1,
              y: 0,
              duration: 1.1,
              ease: 'expo.out',
              stagger: 0.08,
              overwrite: true,
            }),
        });
        const word = root.querySelector('[data-foot-word]');
        if (word?.parentElement) {
          gsap.fromTo(
            word,
            { yPercent: 70 },
            {
              yPercent: 0,
              ease: 'none',
              scrollTrigger: {
                trigger: word.parentElement,
                start: 'top bottom',
                end: 'bottom bottom',
                scrub: true,
              },
            },
          );
        }
      });
    }, root);
    const raf = requestAnimationFrame(() => ScrollTrigger.refresh());
    return () => {
      cancelAnimationFrame(raf);
      ctx.revert();
    };
  }, [rootRef]);
}

export function useCountUp(
  ref: RefObject<HTMLElement | null>,
  value: number,
  format: (n: number) => string,
  reduced: boolean,
): void {
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el || reduced || !registerMotion()) return;
    const state = { v: 0 };
    if (el.getBoundingClientRect().top > window.innerHeight) el.textContent = format(0);
    const ctx = gsap.context(() => {
      gsap.to(state, {
        v: value,
        duration: 2.2,
        ease: 'power3.out',
        onUpdate: () => {
          el.textContent = format(Math.round(state.v));
        },
        scrollTrigger: { trigger: el, start: 'top 88%', once: true },
      });
    });
    return () => {
      ctx.revert();
      el.textContent = format(value);
    };
  }, [ref, value, format, reduced]);
}
