import { useQuery } from '@tanstack/react-query';
import { Fragment } from 'react';
import { api } from '../api';
import { AucChart } from '../components/AucChart';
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
  const registry = useQuery({ queryKey: ['registry'], queryFn: () => api.getRegistry() });
  const benchmark = useQuery({ queryKey: ['benchmark'], queryFn: () => api.getBenchmark() });

  const models =
    registry.data && benchmark.data
      ? mergeRegistryWithBenchmark(
          registry.data.filter((m) => m.input !== 'none'),
          benchmark.data,
        )
      : null;
  const metricGroups = models ? groupByInput(models) : null;

  return (
    <>
      <PageHeader
        title={strings.researchHeading}
        documentTitle={`${strings.researchHeading} — ${strings.appName}`}
        lead={strings.researchIntro}
      />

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
