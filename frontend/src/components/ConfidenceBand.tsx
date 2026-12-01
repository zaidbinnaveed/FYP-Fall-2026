import type { Outcome } from '../domain/outcome';
import { strings } from '../strings';

function pct(x: number): string {
  return `${Math.min(100, Math.max(0, x * 100))}%`;
}

/**
 * Where p falls relative to the Appendix B bands: below τ − m, τ − m to τ + m, τ + m and above.
 * The picture is decorative; the same information is given as text (the facts list and the
 * accessible label of this figure).
 */
export function ConfidenceBand({
  probability,
  tau,
  margin,
  outcome,
}: {
  probability: number;
  tau: number;
  margin: number;
  outcome: Outcome;
}) {
  const lo = Math.max(0, tau - margin);
  const hi = Math.min(1, tau + margin);
  const label = strings.bandSummary(probability.toFixed(3), tau.toFixed(3), margin.toFixed(3));
  return (
    <div className="band">
      <p className="band-caption">{strings.bandHeading}</p>
      <div role="img" aria-label={label}>
        <div className="band-track">
          <span className="band-zone band-zone--non_oscc" style={{ left: 0, width: pct(lo) }} />
          <span
            className="band-zone band-zone--inconclusive"
            style={{ left: pct(lo), width: pct(hi - lo) }}
          />
          <span
            className="band-zone band-zone--oscc_suspected"
            style={{ left: pct(hi), width: pct(1 - hi) }}
          />
          <span
            className={`band-marker band-marker--${outcome}`}
            style={{ left: pct(probability) }}
            aria-hidden="true"
          >
            <span className="band-marker-label">p = {probability.toFixed(3)}</span>
          </span>
        </div>
        <div className="band-scale" aria-hidden="true">
          <span style={{ left: 0 }}>0</span>
          <span style={{ left: pct(lo) }}>{lo.toFixed(3)}</span>
          <span style={{ left: pct(hi) }}>{hi.toFixed(3)}</span>
          <span style={{ left: '100%' }}>1</span>
        </div>
        <ul className="band-legend" aria-hidden="true">
          <li>
            <span className="swatch swatch--non_oscc" />
            {strings.bandZone.low}
          </li>
          <li>
            <span className="swatch swatch--inconclusive" />
            {strings.bandZone.mid}
          </li>
          <li>
            <span className="swatch swatch--oscc_suspected" />
            {strings.bandZone.high}
          </li>
        </ul>
      </div>
    </div>
  );
}
