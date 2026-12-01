import type { ModelWithMetrics } from '../domain/benchmark';
import { hasMetrics } from '../domain/benchmark';
import { strings } from '../strings';

const ROW = 30;
const LABEL_W = 150;
const VALUE_W = 56;
const PLOT_W = 420;
const PAD_TOP = 8;
const AXIS_H = 26;

/**
 * Horizontal AUC-ROC chart with 95% CI whiskers, drawn from the same rows as the table (no new
 * numbers). The table next to it carries the values for screen readers; the chart is a summary.
 */
export function AucChart({ models }: { models: ModelWithMetrics[] }) {
  const rows = models.filter((m) => hasMetrics(m.row));
  if (rows.length === 0) return null;
  const lows = rows.map((m) => m.row?.auc_roc_ci_low ?? m.row?.auc_roc_estimate ?? 1);
  const min = Math.min(0.8, Math.floor(Math.min(...lows) * 10) / 10);
  const x = (v: number) => LABEL_W + ((v - min) / (1 - min)) * PLOT_W;
  const ticks: number[] = [];
  for (let t = min; t <= 1.0001; t += 0.05) ticks.push(Math.round(t * 100) / 100);
  const height = PAD_TOP + rows.length * ROW + AXIS_H;
  const width = LABEL_W + PLOT_W + VALUE_W;
  const summary = rows
    .map((m) => `${m.name} ${m.row?.auc_roc_estimate?.toFixed(3) ?? ''}`)
    .join('; ');

  return (
    <figure className="chart">
      <figcaption className="chart-caption">{strings.chartHeading}</figcaption>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="chart-svg"
        role="img"
        aria-label={`${strings.chartHeading}: ${summary}`}
      >
        {ticks.map((t) => (
          <g key={t}>
            <line
              x1={x(t)}
              x2={x(t)}
              y1={PAD_TOP}
              y2={PAD_TOP + rows.length * ROW}
              className="chart-grid"
            />
            <text x={x(t)} y={height - 8} textAnchor="middle" className="chart-tick">
              {t.toFixed(2)}
            </text>
          </g>
        ))}
        {rows.map((m, i) => {
          const r = m.row;
          const est = r?.auc_roc_estimate ?? 0;
          const lo = r?.auc_roc_ci_low ?? est;
          const hi = r?.auc_roc_ci_high ?? est;
          const cy = PAD_TOP + i * ROW + ROW / 2;
          const tabular = m.family === 'Tabular';
          return (
            <g
              key={m.architecture}
              className={tabular ? 'chart-row chart-row--tabular' : 'chart-row'}
            >
              <text x={LABEL_W - 10} y={cy + 4} textAnchor="end" className="chart-label">
                {m.name}
              </text>
              <rect
                x={LABEL_W}
                y={cy - 7}
                width={Math.max(0, x(est) - LABEL_W)}
                height={14}
                rx={3}
                className="chart-bar"
              />
              <line x1={x(lo)} x2={x(hi)} y1={cy} y2={cy} className="chart-ci" />
              <line x1={x(lo)} x2={x(lo)} y1={cy - 5} y2={cy + 5} className="chart-ci" />
              <line x1={x(hi)} x2={x(hi)} y1={cy - 5} y2={cy + 5} className="chart-ci" />
              <text x={LABEL_W + PLOT_W + 8} y={cy + 4} className="chart-value">
                {est.toFixed(3)}
              </text>
            </g>
          );
        })}
      </svg>
      <p className="chart-note">{strings.chartAxisNote(min.toFixed(2))}</p>
    </figure>
  );
}
