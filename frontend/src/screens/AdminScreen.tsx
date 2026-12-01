import { useQuery } from '@tanstack/react-query';
import { Boxes, CalendarClock, Database, Star, Trophy } from 'lucide-react';
import { api } from '../api';
import { TableWrap } from '../components/TableWrap';
import { KpiCard, PageHeader } from '../components/PageHeader';
import { SourceBadge } from '../components/SourceBadge';
import { ErrorState, Skeleton } from '../components/States';
import {
  bestByAuc,
  hasMetrics,
  latencyText,
  latencyUnit,
  mergeRegistryWithBenchmark,
  metricText,
  paramsText,
  thresholdText,
} from '../domain/benchmark';
import { formatNumber, formatPkt } from '../domain/format';
import type { BenchmarkRow } from '../api/types';
import { strings } from '../strings';

function ciText(row: BenchmarkRow | null): string {
  const lo = formatNumber(row?.auc_roc_ci_low);
  const hi = formatNumber(row?.auc_roc_ci_high);
  return lo && hi ? `[${lo}, ${hi}]` : strings.notApplicable;
}

/** UC-ADM-03 (mock): model registry with benchmark metrics; shows which model is active. */
export function AdminScreen() {
  const registry = useQuery({ queryKey: ['registry'], queryFn: () => api.getRegistry() });
  const benchmark = useQuery({ queryKey: ['benchmark'], queryFn: () => api.getBenchmark() });
  const context = useQuery({ queryKey: ['report-context'], queryFn: () => api.getReportContext() });
  const na = strings.notApplicable;

  const header = (
    <PageHeader
      title={strings.adminHeading}
      documentTitle={`${strings.adminHeading} — ${strings.appName}`}
      lead={strings.adminNote}
    />
  );

  if (registry.isError || benchmark.isError) {
    return (
      <>
        {header}
        <ErrorState
          onRetry={() => {
            void registry.refetch();
            void benchmark.refetch();
          }}
        />
      </>
    );
  }

  if (!registry.data || !benchmark.data) {
    return (
      <>
        {header}
        <div className="kpi-grid">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="kpi">
              <Skeleton lines={2} />
            </div>
          ))}
        </div>
        <div className="card">
          <Skeleton lines={6} />
        </div>
      </>
    );
  }

  const merged = mergeRegistryWithBenchmark(registry.data, benchmark.data);
  const scored = merged.filter((m) => m.registry?.input !== 'none');
  const withMetrics = scored.filter((m) => hasMetrics(m.row));
  const best = bestByAuc(scored);
  const fromReport = benchmark.data.source === 'report';
  const runs = fromReport ? (context.data?.runs ?? {}) : {};
  const dataset = fromReport ? (context.data?.dataset ?? null) : null;

  return (
    <>
      {header}

      <section aria-labelledby="sources-heading" className="sources">
        <h2 id="sources-heading" className="sources-title">
          {strings.sourcesHeading}
        </h2>
        <dl className="sources-list">
          <div>
            <dt>{strings.sourceMetricsLabel}</dt>
            <dd>
              <SourceBadge
                source={benchmark.data.source}
                generatedAt={benchmark.data.generatedAt}
              />
            </dd>
          </div>
          <div>
            <dt>{strings.sourceRegistryLabel}</dt>
            <dd>
              <SourceBadge source="sample" label={strings.registrySampleChip} />
            </dd>
          </div>
        </dl>
      </section>

      <div className="kpi-grid">
        <KpiCard
          icon={<Trophy aria-hidden="true" size={18} />}
          label={strings.kpiBestAuc}
          value={formatNumber(best?.row?.auc_roc_estimate) ?? na}
          detail={best ? `${best.name} · 95% CI ${ciText(best.row)}` : undefined}
        />
        <KpiCard
          icon={<Boxes aria-hidden="true" size={18} />}
          label={strings.kpiModels}
          value={strings.kpiModelsValue(withMetrics.length, scored.length)}
          detail="CNN · ViT · tabular"
        />
        <KpiCard
          icon={<Database aria-hidden="true" size={18} />}
          label={strings.kpiDataset}
          value={dataset ? dataset.images.toLocaleString('en-GB') : na}
          detail={
            dataset
              ? strings.kpiDatasetSplit(dataset.split.train, dataset.split.val, dataset.split.test)
              : strings.kpiDatasetMissing
          }
        />
        <KpiCard
          icon={<CalendarClock aria-hidden="true" size={18} />}
          label={strings.kpiReport}
          value={
            fromReport && benchmark.data.generatedAt
              ? formatPkt(benchmark.data.generatedAt).split(',')[0]
              : na
          }
          detail={
            fromReport && benchmark.data.generatedAt
              ? `${formatPkt(benchmark.data.generatedAt).split(', ')[1] ?? ''} PKT`
              : strings.kpiNoReport
          }
        />
      </div>

      <section aria-labelledby="registry-heading" className="card section">
        <div className="section-head">
          <h2 id="registry-heading" className="card-title">
            {strings.registryHeading}
          </h2>
        </div>
        <TableWrap label={strings.registryHeading} scroll>
          <table className="table table--dense">
            <caption>
              <SourceBadge
                source={benchmark.data.source}
                generatedAt={benchmark.data.generatedAt}
              />
            </caption>
            <thead>
              <tr>
                <th scope="col">{strings.colModel}</th>
                <th scope="col">{strings.colFamily}</th>
                <th scope="col">{strings.colStatus}</th>
                <th scope="col" className="num">
                  {strings.colAuc}
                </th>
                <th scope="col" className="num">
                  {strings.colRecall}
                </th>
                <th scope="col" className="num">
                  {strings.colThreshold}
                </th>
                <th scope="col" className="num">
                  {strings.colParams}
                </th>
                <th scope="col" className="num">
                  {strings.colLatency}
                </th>
              </tr>
            </thead>
            <tbody>
              {merged.map((m) => {
                const active = m.registry?.status === 'active';
                const isDemo = m.registry?.input === 'none';
                const run = runs[m.architecture];
                return (
                  <tr key={m.architecture} className={active ? 'row--active' : undefined}>
                    <th scope="row">
                      <span className="model-name">
                        {m.name}
                        {active ? (
                          <strong className="active-pill">
                            <Star aria-hidden="true" size={12} />
                            {strings.activeYes}
                          </strong>
                        ) : (
                          <span className="visually-hidden"> ({strings.notActive})</span>
                        )}
                      </span>
                      {run ? (
                        <span className="model-sub">
                          {strings.runFolderLabel}: <code>{run}</code>
                        </span>
                      ) : (
                        m.registry && (
                          <span className="model-sub">
                            {strings.versionLabel}: <code>{m.registry.version}</code>
                          </span>
                        )
                      )}
                    </th>
                    <td>{m.family}</td>
                    <td>{m.registry ? strings.registryStatus[m.registry.status] : na}</td>
                    {hasMetrics(m.row) ? (
                      <>
                        <td className="num">{metricText(m.row, 'auc_roc') ?? na}</td>
                        <td className="num">{metricText(m.row, 'recall') ?? na}</td>
                        <td className="num">{thresholdText(m.row) ?? na}</td>
                        <td className="num">{paramsText(m.row) ?? na}</td>
                        <td className="num">
                          {latencyText(m.row) ?? na}
                          <span className="unit">{strings.latencyUnit[latencyUnit(m.family)]}</span>
                        </td>
                      </>
                    ) : (
                      <td colSpan={5} className="muted">
                        {isDemo ? na : strings.notYetRun}
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </TableWrap>
        <p className="muted small">{strings.dummyModelNote}</p>
        {benchmark.data.notes.length > 0 && (
          <>
            <h3 className="subhead">{strings.reportNotes}</h3>
            <ul>
              {benchmark.data.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          </>
        )}
      </section>
    </>
  );
}
