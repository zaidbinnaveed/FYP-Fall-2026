import { useMemo } from 'react';
import { mulberry32 } from '../vendor/cairn/motion';
import { copy } from './copy';

interface Blob {
  cx: number;
  cy: number;
  rx: number;
  ry: number;
  rot: number;
  fill: string;
}

interface Nucleus {
  cx: number;
  cy: number;
  r: number;
  fill: string;
}

const STROMA = ['#efb6cb', '#e7a2bd', '#f3c6d6', '#dc93b2'];
const NUCLEI = ['#5b2f86', '#6d3d9a', '#46246b', '#7b4aa8'];

function drawTissue(seed: number): { blobs: Blob[]; nuclei: Nucleus[] } {
  const rnd = mulberry32(seed);
  const pick = <T,>(list: readonly T[]): T => list[Math.floor(rnd() * list.length)] as T;
  const blobs: Blob[] = [];
  for (let i = 0; i < 22; i++) {
    blobs.push({
      cx: 20 + rnd() * 380,
      cy: 18 + rnd() * 200,
      rx: 26 + rnd() * 54,
      ry: 14 + rnd() * 30,
      rot: rnd() * 180,
      fill: pick(STROMA),
    });
  }
  const nuclei: Nucleus[] = [];
  for (let i = 0; i < 150; i++) {
    const cluster = i % 3 === 0;
    nuclei.push({
      cx: cluster ? 250 + rnd() * 120 : 12 + rnd() * 396,
      cy: cluster ? 60 + rnd() * 110 : 10 + rnd() * 216,
      r: 1.6 + rnd() * (cluster ? 3.6 : 2.4),
      fill: pick(NUCLEI),
    });
  }
  return { blobs, nuclei };
}

export function HeroArt() {
  const { blobs, nuclei } = useMemo(() => drawTissue(7), []);
  return (
    <figure className="ln-slide">
      <div className="ln-slide-glass">
        <svg viewBox="0 0 420 236" role="img" aria-label={copy.hero.artLabel}>
          <rect width="420" height="236" rx="10" fill="#fbeef3" />
          <g opacity="0.92">
            {blobs.map((b, k) => (
              <ellipse
                key={k}
                cx={b.cx}
                cy={b.cy}
                rx={b.rx}
                ry={b.ry}
                fill={b.fill}
                transform={`rotate(${b.rot.toFixed(1)} ${b.cx.toFixed(1)} ${b.cy.toFixed(1)})`}
              />
            ))}
          </g>
          <g opacity="0.85">
            {nuclei.map((n, k) => (
              <circle key={k} cx={n.cx} cy={n.cy} r={n.r} fill={n.fill} />
            ))}
          </g>
          <rect
            x="244"
            y="52"
            width="134"
            height="126"
            rx="8"
            fill="none"
            stroke="#0f172a"
            strokeWidth="2"
            strokeDasharray="6 5"
          />
        </svg>
      </div>
      <figcaption className="ln-slide-caption">{copy.hero.artCaption}</figcaption>
      <ol className="ln-slide-steps" aria-label={copy.how.kicker}>
        {copy.hero.artSteps.map((step, k) => (
          <li key={step}>
            <span aria-hidden="true">{String(k + 1).padStart(2, '0')}</span>
            {step}
          </li>
        ))}
      </ol>
    </figure>
  );
}
