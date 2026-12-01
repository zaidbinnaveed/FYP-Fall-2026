import { Award, Medal } from 'lucide-react';
import type { Benchmark, BenchmarkRow, ReportContext } from '../api/types';
import { SourceBadge } from '../components/SourceBadge';
import { hasMetrics } from '../domain/benchmark';
import { CountUp } from '../vendor/cairn/Cairn';
import { copy } from './copy';
import { aucText, buildResultsView, displayName, formatCount, position } from './results';

const t = copy.results;

function Interval({ row, min }: { row: BenchmarkRow; min: number }) {
  if (!hasMetrics(row)) return null;
  const est = row.auc_roc_estimate ?? 0;
  const lo = row.auc_roc_ci_low ?? est;
  const hi = row.auc_roc_ci_high ?? est;
  const left = position(lo, min);
  const right = position(hi, min);
  return (
    <span className="ln-interval" aria-hidden="true">
      <span className="ln-interval-track" />
      <span
        className="ln-interval-ci"
        style={{ left: `${left}%`, width: `${Math.max(0.5, right - left)}%` }}
      />
      <span className="ln-interval-dot" style={{ left: `${position(est, min)}%` }} />
    </span>
  );
}

function ModelTable({
  caption,
  heading,
  rows,
  selected,
  runnerUp,
  min,
}: {
  caption: string;
  heading: string;
  rows: BenchmarkRow[];
  selected: string | null;
  runnerUp: string | null;
  min: number;
}) {
  if (rows.length === 0) return null;
  return (
    <div className="ln-table-card" data-reveal="">
      <h3 className="ln-table-heading">{heading}</h3>
      <div className="ln-table-scroll">
        <table className="ln-table">
          <caption className="cnl-sr">{caption}</caption>
          <thead>
            <tr>
              <th scope="col">{t.columns.model}</th>
              <th scope="col">{t.columns.auc}</th>
              <th scope="col" className="ln-col-range">
                <span className="ln-range-head">
                  <span>{min.toFixed(2)}</span>
                  <span>1.00</span>
                </span>
                <span className="cnl-sr">{t.columns.range}</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const isSelected = row.architecture === selected;
              const isRunnerUp = row.architecture === runnerUp;
              return (
                <tr
                  key={row.architecture}
                  className={isSelected ? 'is-selected' : isRunnerUp ? 'is-runner-up' : undefined}
                >
                  <th scope="row">
                    <span className="ln-model">{displayName(row)}</span>
                    {row.family && row.family !== 'Tabular' ? (
                      <span className="ln-family">{row.family}</span>
                    ) : null}
                    {isSelected ? (
                      <span className="ln-tag ln-tag--selected">
                        <Award aria-hidden="true" size={14} />
                        {t.selected}
                      </span>
                    ) : null}
                    {isRunnerUp ? (
                      <span className="ln-tag ln-tag--runner">
                        <Medal aria-hidden="true" size={14} />
                        {t.runnerUp}
                      </span>
                    ) : null}
                  </th>
                  <td className="ln-num">{aucText(row)}</td>
                  <td className="ln-col-range">
                    <Interval row={row} min={min} />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function DatasetStats({
  context,
  reduced,
}: {
  context: ReportContext | null | undefined;
  reduced: boolean;
}) {
  const dataset = context?.dataset ?? null;
  if (!dataset) {
    return <p className="ln-muted-note">{t.datasetUnavailable}</p>;
  }
  const items = [
    { value: dataset.images, label: t.datasetStats.images },
    { value: dataset.split.train, label: t.datasetStats.train },
    { value: dataset.split.val, label: t.datasetStats.val },
    { value: dataset.split.test, label: t.datasetStats.test },
  ];
  return (
    <dl className="cnl-stat-grid ln-stats">
      {items.map((item) => (
        <div key={item.label} className="cnl-stat" data-reveal="">
          <dt className="cnl-sr">{item.label}</dt>
          <dd>
            <b>
              <CountUp value={item.value} format={formatCount} reduced={reduced} />
            </b>
            <span className="cnl-stat-label" aria-hidden="true">
              {item.label}
            </span>
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function ResultsSection({
  benchmark,
  context,
  reduced,
}: {
  benchmark: Benchmark | undefined;
  context: ReportContext | null | undefined;
  reduced: boolean;
}) {
  const view = benchmark ? buildResultsView(benchmark) : null;
  return (
    <section
      id="results"
      className="ln-section ln-results"
      aria-labelledby="results-title"
      tabIndex={-1}
      data-sec=""
    >
      <div className="cnl-sec-head">
        <p className="cnl-kicker">{t.kicker}</p>
        <h2 id="results-title" className="cnl-h2">
          {t.title}
        </h2>
        <p className="cnl-sec-text">{t.text}</p>
        {benchmark ? (
          <p className="ln-source">
            <SourceBadge source={benchmark.source} generatedAt={benchmark.generatedAt} />
          </p>
        ) : null}
      </div>

      <h3 className="cnl-sr">{t.datasetHeading}</h3>
      <DatasetStats context={context} reduced={reduced} />

      {view && benchmark ? (
        <>
          {benchmark.source === 'sample' ? <p className="ln-sample-note">{t.sampleNote}</p> : null}
          <div className="ln-tables">
            <ModelTable
              caption={t.imageCaption}
              heading={t.imageHeading}
              rows={view.image}
              selected={view.selected}
              runnerUp={view.runnerUp}
              min={view.scaleMin}
            />
            <ModelTable
              caption={t.tabularCaption}
              heading={t.tabularHeading}
              rows={view.tabular}
              selected={view.selected}
              runnerUp={view.runnerUp}
              min={view.scaleMin}
            />
          </div>
          {view.showSelectionNote ? (
            <aside className="ln-selection" aria-labelledby="selection-title" data-reveal="">
              <h3 id="selection-title">{t.selectionTitle}</h3>
              <p>{t.selectionRule}</p>
              <p>
                <strong>{t.selectionSignificance}</strong>
              </p>
              <p>{t.selectionCaveat}</p>
            </aside>
          ) : null}
        </>
      ) : (
        <p className="ln-muted-note" role="status">
          {t.loading}
        </p>
      )}
    </section>
  );
}
