/** Joins the model registry with benchmark rows (from the report or sample fixtures). */
import type { Benchmark, BenchmarkRow, RegistryModel } from '../api/types';
import { formatCi, formatNumber, formatParams } from './format';

export const NOT_YET_RUN = 'not yet run';

export interface ModelWithMetrics {
  architecture: string;
  name: string;
  family: string;
  registry: RegistryModel | null;
  /** `null` when the source has no row for this model. */
  row: BenchmarkRow | null;
}

export function mergeRegistryWithBenchmark(
  registry: RegistryModel[],
  benchmark: Benchmark,
): ModelWithMetrics[] {
  const byArch = new Map(benchmark.rows.map((r) => [r.architecture, r]));
  const merged: ModelWithMetrics[] = registry.map((m) => ({
    architecture: m.architecture,
    name: m.name,
    family: m.family,
    registry: m,
    row: byArch.get(m.architecture) ?? null,
  }));
  for (const row of benchmark.rows) {
    if (!registry.some((m) => m.architecture === row.architecture)) {
      merged.push({
        architecture: row.architecture,
        name: row.model,
        family: row.family ?? '',
        registry: null,
        row,
      });
    }
  }
  return merged;
}

export function hasMetrics(row: BenchmarkRow | null): row is BenchmarkRow {
  return row !== null && row.status !== NOT_YET_RUN && row.auc_roc_estimate != null;
}

export type MetricName = 'auc_roc' | 'recall' | 'specificity' | 'f1';

/** Text for a metric cell; `null` when there is no value. */
export function metricText(row: BenchmarkRow, metric: MetricName): string | null {
  return formatCi(row[`${metric}_estimate`], row[`${metric}_ci_low`], row[`${metric}_ci_high`]);
}

/** τ to 3 decimals, as in every research document (U4). */
export function thresholdText(row: BenchmarkRow): string | null {
  return formatNumber(row.threshold, 3);
}

export function paramsText(row: BenchmarkRow): string | null {
  return formatParams(row.parameter_count);
}

/** Mean CPU latency to 1 decimal, as in `docs/results/baseline_fyp1.md`. */
export function latencyText(row: BenchmarkRow): string | null {
  return formatNumber(row.cpu_latency_mean_ms, 1);
}

/** What one latency measurement covers (`docs/results/cost.md`): an image patch or a feature row (U3). */
export function latencyUnit(family: string): 'image' | 'tabular' {
  return family === 'Tabular' ? 'tabular' : 'image';
}

/** Splits models into image models (CNN, ViT) and tabular models, keeping their order. */
export function groupByInput<T extends { family: string }>(
  models: T[],
): { image: T[]; tabular: T[] } {
  return {
    image: models.filter((m) => m.family !== 'Tabular' && m.family !== 'Demo'),
    tabular: models.filter((m) => m.family === 'Tabular'),
  };
}

/** Highest test AUC among models with metrics; `null` when none has metrics. */
export function bestByAuc(models: ModelWithMetrics[]): ModelWithMetrics | null {
  let best: ModelWithMetrics | null = null;
  for (const m of models) {
    if (!hasMetrics(m.row)) continue;
    const auc = m.row.auc_roc_estimate ?? -1;
    if (best === null || auc > (best.row?.auc_roc_estimate ?? -1)) best = m;
  }
  return best;
}
