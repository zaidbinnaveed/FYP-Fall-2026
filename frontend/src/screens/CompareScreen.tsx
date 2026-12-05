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
  paramsText,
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
          <td className="num">{metricText(m.row, 'accuracy') ?? na}</td>
          <td className="num">{metricText(m.row, 'precision') ?? na}</td>
          <td className="num">{metricText(m.row, 'recall') ?? na}</td>
          <td className="num">{metricText(m.row, 'specificity') ?? na}</td>
          <td className="num">{metricText(m.row, 'f1') ?? na}</td>
          <td className="num">{paramsText(m.row) ?? na}</td>
          <td className="num">
            {latencyText(m.row) ?? na}
            <span className="unit">{strings.latencyUnit[latencyUnit(m.family)]}</span>
          </td>
        </>
      ) : (
        <td colSpan={8} className="muted">
          {strings.notYetRun}
        </td>
      )}
    </tr>
  ));
}

export function CompareScreen() {
  const context = useQuery({ queryKey: ['report-context'], queryFn: () => api.getReportContext() });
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

      <section className="card section">
        <h2>How to read the results</h2>
        <p>
          AUC-ROC measures how well a model separates the two classes across decision thresholds.
          The confidence interval describes uncertainty in that estimate.
        </p>
        {context.data?.dataset && (
          <p>
            Dataset of {context.data.dataset.images.toLocaleString('en-US')} tissue images after
            deduplication. The study used {context.data.dataset.split.train} for training,{' '}
            {context.data.dataset.split.val} for validation, and {context.data.dataset.split.test}{' '}
            for testing.
          </p>
        )}
        <details>
          <summary>Metrics and study limitations</summary>
          <p>
            Recall is the share of OSCC images identified by the model. Specificity is the share of
            non-OSCC images correctly identified. F1 balances precision and recall, and precision is
            the share of positive predictions that were correct in the study.
          </p>
          <p>
            ViT-B/16 had the highest observed test AUC. The study did not establish a statistically
            significant difference from EfficientNet-B0. The study used one training seed and
            grouped images by similarity because patient identifiers were unavailable.
          </p>
        </details>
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
                      Accuracy
                    </th>
                    <th scope="col" className="num">
                      Precision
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
                      Parameters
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
                      <GroupRow label={label} colSpan={10} />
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
      <section className="card section">
        <h2>Supplementary visual retrieval experiment</h2>
        <p>
          The supplementary comparison used the same 176 archived test images for three conditions.
          Accuracy counted invalid responses as incorrect.
        </p>
        <dl className="stack">
          <div>
            <dt>ViT-B/16</dt>
            <dd>96.6% accuracy (170 of 176)</dd>
          </div>
          <div>
            <dt>Qwen2.5-VL-7B with direct prompting</dt>
            <dd>65.9% accuracy (116 of 176)</dd>
          </div>
          <div>
            <dt>Qwen2.5-VL-7B with retrieved training examples</dt>
            <dd>19.9% accuracy (35 of 176)</dd>
          </div>
        </dl>
        <details>
          <summary>ViT-B/16 confusion matrix at the validation threshold</summary>
          <p>
            Of the 176 test images, 133 were true positives, 37 true negatives, 4 false positives,
            and 2 false negatives.
          </p>
        </details>
        <p>
          The retrieval condition produced 138 instruction echoes that the strict scoring rule
          marked invalid. The experiment demonstrates sensitivity to output format in this setup.
          Aster uses text references for educational responses.
        </p>
      </section>
    </>
  );
}
