import { useQuery } from '@tanstack/react-query';
import { Fragment } from 'react';
import { useSearchParams } from 'react-router';
import { api } from '../api';
import type { ComparisonRow } from '../api/types';
import { AucChart } from '../components/AucChart';
import { OutcomeBadge } from '../components/OutcomeBadge';
import { TableWrap } from '../components/TableWrap';
import { PageHeader } from '../components/PageHeader';
import { SourceBadge } from '../components/SourceBadge';
import { ErrorState, Skeleton } from '../components/States';
import {
  groupByInput,
  hasMetrics,
  latencyText,
  latencyUnit,
  mergeRegistryWithBenchmark,
  metricText,
  type ModelWithMetrics,
} from '../domain/benchmark';
import { strings } from '../strings';

function GroupRow({ label, colSpan }: { label: string; colSpan: number }) {
  return (
    <tr className="group-row">
      <th scope="colgroup" colSpan={colSpan}>
        {label}
      </th>
    </tr>
  );
}

function PredictionRows({ rows }: { rows: ComparisonRow[] }) {
  const na = strings.notApplicable;
  return rows.map((row) => (
    <tr key={row.architecture}>
      <th scope="row">{row.name}</th>
      <td>{row.family}</td>
      <td className="num">{row.probability === null ? na : row.probability.toFixed(3)}</td>
      <td className="num">{row.tau === null ? na : row.tau.toFixed(3)}</td>
      <td>{row.outcome ? <OutcomeBadge outcome={row.outcome} size="sm" /> : na}</td>
    </tr>
  ));
}

function MetricRows({ models }: { models: ModelWithMetrics[] }) {
  const na = strings.notApplicable;
  return models.map((m) => (
    <tr key={m.architecture}>
      <th scope="row">{m.name}</th>
      <td>{m.family}</td>
      {hasMetrics(m.row) ? (
        <>
          <td className="num">{metricText(m.row, 'auc_roc') ?? na}</td>
          <td className="num">{metricText(m.row, 'recall') ?? na}</td>
          <td className="num">{metricText(m.row, 'specificity') ?? na}</td>
          <td className="num">{metricText(m.row, 'f1') ?? na}</td>
          <td className="num">
            {latencyText(m.row) ?? na}
            <span className="unit">{strings.latencyUnit[latencyUnit(m.family)]}</span>
          </td>
        </>
      ) : (
        <td colSpan={5} className="muted">
          {strings.notYetRun}
        </td>
      )}
    </tr>
  ));
}

/** UC-SCR-03: CNN, ViT and tabular models side by side. */
export function CompareScreen() {
  const [params, setParams] = useSearchParams();
  const cases = useQuery({ queryKey: ['sample-cases'], queryFn: () => api.listSampleCases() });
  const caseId = params.get('case') ?? cases.data?.[0]?.id ?? '';
  const comparison = useQuery({
    queryKey: ['comparison', caseId],
    queryFn: () => api.getComparison(caseId),
    enabled: caseId !== '',
  });
  const registry = useQuery({ queryKey: ['registry'], queryFn: () => api.getRegistry() });
  const benchmark = useQuery({ queryKey: ['benchmark'], queryFn: () => api.getBenchmark() });

  const models =
    registry.data && benchmark.data
      ? mergeRegistryWithBenchmark(
          registry.data.filter((m) => m.input !== 'none'),
          benchmark.data,
        )
      : null;
  const predictionGroups = comparison.data ? groupByInput(comparison.data) : null;
  const metricGroups = models ? groupByInput(models) : null;

  return (
    <>
      <PageHeader
        title={strings.compareHeading}
        documentTitle={`${strings.compareHeading} — ${strings.appName}`}
        lead={strings.compareIntro}
      >
        <div className="field field--inline">
          <label htmlFor="compare-case">{strings.compareCaseLabel}</label>
          <select
            id="compare-case"
            className="input select"
            value={caseId}
            onChange={(e) => setParams({ case: e.target.value })}
          >
            {(cases.data ?? []).map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
        </div>
      </PageHeader>

      <section aria-labelledby="pred-heading" className="card section">
        <div className="section-head">
          <h2 id="pred-heading" className="card-title">
            {strings.comparePredictionsHeading}
          </h2>
        </div>
        {comparison.isError ? (
          <ErrorState onRetry={() => void comparison.refetch()} />
        ) : predictionGroups ? (
          <TableWrap label={strings.comparePredictionsHeading}>
            <table className="table">
              <caption>
                <SourceBadge source="sample" />
              </caption>
              <thead>
                <tr>
                  <th scope="col">{strings.colModel}</th>
                  <th scope="col">{strings.colFamily}</th>
                  <th scope="col" className="num">
                    {strings.colProbability}
                  </th>
                  <th scope="col" className="num">
                    {strings.colThreshold}
                  </th>
                  <th scope="col">{strings.colOutcome}</th>
                </tr>
              </thead>
              <tbody>
                <GroupRow label={strings.groupImage} colSpan={5} />
                <PredictionRows rows={predictionGroups.image} />
                <GroupRow label={strings.groupTabular} colSpan={5} />
                <PredictionRows rows={predictionGroups.tabular} />
              </tbody>
            </table>
          </TableWrap>
        ) : (
          <Skeleton lines={5} />
        )}
        <p className="muted small">{strings.tabularNote}</p>
      </section>

      <section aria-labelledby="metrics-heading" className="card section">
        <div className="section-head">
          <h2 id="metrics-heading" className="card-title">
            {strings.compareMetricsHeading}
          </h2>
        </div>
        {benchmark.isError || registry.isError ? (
          <ErrorState
            onRetry={() => {
              void benchmark.refetch();
              void registry.refetch();
            }}
          />
        ) : models && metricGroups && benchmark.data ? (
          <div className="metrics-layout">
            <TableWrap label={strings.compareMetricsHeading}>
              <table className="table">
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
                    <th scope="col" className="num">
                      {strings.colAuc}
                    </th>
                    <th scope="col" className="num">
                      {strings.colRecall}
                    </th>
                    <th scope="col" className="num">
                      {strings.colSpecificity}
                    </th>
                    <th scope="col" className="num">
                      {strings.colF1}
                    </th>
                    <th scope="col" className="num">
                      {strings.colLatency}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {(
                    [
                      [strings.groupImage, metricGroups.image],
                      [strings.groupTabular, metricGroups.tabular],
                    ] as const
                  ).map(([label, group]) => (
                    <Fragment key={label}>
                      <GroupRow label={label} colSpan={7} />
                      <MetricRows models={group} />
                    </Fragment>
                  ))}
                </tbody>
              </table>
            </TableWrap>
            <AucChart models={[...metricGroups.image, ...metricGroups.tabular]} />
          </div>
        ) : (
          <Skeleton lines={6} />
        )}
      </section>
    </>
  );
}
