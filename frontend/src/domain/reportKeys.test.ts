import { describe, expect, it } from 'vitest';
import { parseReportContext } from '../api/report';
import type { Benchmark } from '../api/types';
import { sampleBenchmarkRows, sampleRegistry } from '../fixtures/models';
import { groupByInput, mergeRegistryWithBenchmark } from './benchmark';

/**
 * Architecture keys written by `oscc-ml report` in summary.json (FYP-I report, 30 Nov 2026:
 * `package.json` "models"). U1: the registry must use the same keys, or every model the report
 * lists appears twice (once "not yet run", once with numbers).
 */
const REPORT_ARCHITECTURES = [
  'resnet50',
  'efficientnet_b0',
  'densenet121',
  'vit_b_16',
  'tab_logreg',
  'tab_random_forest',
  'tab_gradient_boosting',
];

describe('registry keys match the research report (U1)', () => {
  it('has a registry entry for every architecture the report writes', () => {
    const keys = sampleRegistry.map((m) => m.architecture);
    for (const arch of REPORT_ARCHITECTURES) expect(keys).toContain(arch);
  });

  it('sample benchmark rows use the same keys as the registry', () => {
    const keys = new Set(sampleRegistry.map((m) => m.architecture));
    for (const row of sampleBenchmarkRows) expect(keys.has(row.architecture)).toBe(true);
  });

  it('merging a report with every model gives one row per model and no "not yet run"', () => {
    const report: Benchmark = {
      source: 'report',
      generatedAt: null,
      notes: [],
      rows: REPORT_ARCHITECTURES.map((architecture) => ({
        architecture,
        model: `${architecture} (report name)`,
        status: 'completed',
        auc_roc_estimate: 0.9,
      })),
    };
    const registry = sampleRegistry.filter((m) => m.input !== 'none');
    const merged = mergeRegistryWithBenchmark(registry, report);
    expect(merged).toHaveLength(REPORT_ARCHITECTURES.length);
    expect(merged.every((m) => m.registry !== null && m.row !== null)).toBe(true);
    const { image, tabular } = groupByInput(merged);
    expect(image.map((m) => m.architecture)).toEqual(REPORT_ARCHITECTURES.slice(0, 4));
    expect(tabular.map((m) => m.architecture)).toEqual(REPORT_ARCHITECTURES.slice(4));
  });
});

describe('report context (run folder names and dataset counts, U2)', () => {
  it('parses runs and dataset counts', () => {
    expect(
      parseReportContext({
        runs: { resnet50: '20261130T052133Z_resnet50_42' },
        dataset: { images: 10, split: { train: 6, val: 2, test: 2 } },
      }),
    ).toEqual({
      runs: { resnet50: '20261130T052133Z_resnet50_42' },
      dataset: { images: 10, split: { train: 6, val: 2, test: 2 } },
    });
  });

  it('accepts a file without a dataset', () => {
    expect(parseReportContext({ runs: {} })).toEqual({ runs: {}, dataset: null });
  });

  it.each([
    ['not an object', []],
    ['a run name that is not text', { runs: { resnet50: 3 } }],
    ['a fractional count', { dataset: { images: 1.5, split: { train: 1, val: 0, test: 0 } } }],
  ])('rejects %s', (_label, raw) => {
    expect(parseReportContext(raw)).toBeNull();
  });
});
