import type { Benchmark, BenchmarkRow } from '../api/types';
import { hasMetrics } from '../domain/benchmark';
import { formatCi } from '../domain/format';
import { copy } from './copy';

export interface ResultsView {
  image: BenchmarkRow[];
  tabular: BenchmarkRow[];
  selected: string | null;
  runnerUp: string | null;
  showSelectionNote: boolean;
  scaleMin: number;
}

function rankKey(row: BenchmarkRow): [number, number] {
  return [Math.round((row.auc_roc_estimate ?? -1) * 1000), row.recall_estimate ?? -1];
}

function byRank(a: BenchmarkRow, b: BenchmarkRow): number {
  const ma = hasMetrics(a);
  const mb = hasMetrics(b);
  if (ma !== mb) return ma ? -1 : 1;
  const [aucA, recA] = rankKey(a);
  const [aucB, recB] = rankKey(b);
  return aucB - aucA || recB - recA;
}

export function buildResultsView(benchmark: Benchmark): ResultsView {
  const rows = [...benchmark.rows].sort(byRank);
  const ranked = rows.filter((r) => hasMetrics(r));
  const fromReport = benchmark.source === 'report';
  const selected = fromReport ? (ranked[0]?.architecture ?? null) : null;
  const runnerUp = fromReport ? (ranked[1]?.architecture ?? null) : null;
  const lows = ranked.map((r) => r.auc_roc_ci_low ?? r.auc_roc_estimate ?? 1);
  const scaleMin = lows.length ? Math.min(0.9, Math.floor(Math.min(...lows) * 20) / 20) : 0.5;
  return {
    image: rows.filter((r) => r.family !== 'Tabular'),
    tabular: rows.filter((r) => r.family === 'Tabular'),
    selected,
    runnerUp,
    showSelectionNote: selected === 'vit_b_16' && runnerUp === 'efficientnet_b0',
    scaleMin,
  };
}

export function displayName(row: BenchmarkRow): string {
  const suffix = copy.results.tabularSuffix;
  return row.model.endsWith(suffix) ? row.model.slice(0, -suffix.length) : row.model;
}

export function aucText(row: BenchmarkRow): string {
  if (!hasMetrics(row)) return copy.results.notYetRun;
  return formatCi(row.auc_roc_estimate, row.auc_roc_ci_low, row.auc_roc_ci_high) ?? '';
}

export function position(value: number, min: number): number {
  const clamped = Math.min(1, Math.max(min, value));
  return ((clamped - min) / (1 - min)) * 100;
}

export function formatCount(n: number): string {
  return n.toLocaleString('en-US');
}
