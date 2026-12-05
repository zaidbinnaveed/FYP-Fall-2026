import { screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { json, mockFetch, SIGNED_IN } from '../test/fetchMock';
import { api } from '../api';
import { strings } from '../strings';
import { defined, expectNoAxeViolations, renderApp } from '../test/render';

beforeEach(() => {
  mockFetch({
    '/users/me': () => json(200, { ...SIGNED_IN, user: { ...SIGNED_IN.user, role: 'admin' } }),
    '/users/admin-access': () => json(200, { authorized: true }),
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe('Admin benchmark and model registry (UC-ADM-03, mock)', () => {
  it('shows the registry with the active model and sample-data label', async () => {
    renderApp('/admin');
    const table = await screen.findByRole('table');
    expect(within(table).getByText(strings.sourceSample)).toBeVisible();
    const active = within(table)
      .getByRole('rowheader', { name: /Demo model/ })
      .closest('tr');
    expect(within(defined(active)).getAllByText(strings.activeYes)).toHaveLength(2);
    for (const col of [
      strings.colModel,
      strings.colFamily,
      strings.colStatus,
      strings.colAuc,
      strings.colRecall,
      strings.colThreshold,
      strings.colParams,
      strings.colLatency,
    ]) {
      expect(within(table).getByRole('columnheader', { name: col })).toBeVisible();
    }
    const resnet = within(table)
      .getByRole('rowheader', { name: /ResNet50/ })
      .closest('tr');
    expect(within(defined(resnet)).getByText('0.900 [0.850, 0.940]')).toBeVisible();
    await expectNoAxeViolations();
  });

  it('uses the research report when present and marks missing runs "not yet run"', async () => {
    vi.spyOn(api, 'getBenchmark').mockResolvedValue({
      source: 'report',
      generatedAt: '2026-11-20T08:00:00Z',
      notes: ['Only seed 42.'],
      rows: [
        {
          architecture: 'resnet50',
          model: 'ResNet50',
          family: 'CNN',
          status: 'completed',
          auc_roc_estimate: 0.111,
          auc_roc_ci_low: 0.1,
          auc_roc_ci_high: 0.2,
        },
        { architecture: 'vit_b_16', model: 'ViT-B/16', status: 'not yet run' },
      ],
    });
    renderApp('/admin');
    const table = await screen.findByRole('table');
    expect(
      within(table).getByText(new RegExp(`^${strings.sourceReport} — Report generated`)),
    ).toBeVisible();
    expect(within(table).queryByText(strings.sourceSample)).toBeNull();
    expect(within(table).getByText('0.111 [0.100, 0.200]')).toBeVisible();
    const vit = within(table)
      .getByRole('rowheader', { name: /ViT-B\/16/ })
      .closest('tr');
    expect(within(defined(vit)).getByText(strings.notYetRun)).toBeVisible();
    expect(screen.getByText('Only seed 42.')).toBeVisible();
    await expectNoAxeViolations();
  });
});

describe('Admin dashboard with the real report shape (U1, U2, U3)', () => {
  it('shows each tabular model once, with run folders, KPI cards and latency units', async () => {
    vi.spyOn(api, 'getBenchmark').mockResolvedValue({
      source: 'report',
      generatedAt: '2026-11-30T13:08:35Z',
      notes: [],
      rows: [
        {
          architecture: 'vit_b_16',
          model: 'ViT-B/16',
          family: 'ViT',
          status: 'completed',
          auc_roc_estimate: 0.75,
          auc_roc_ci_low: 0.7,
          auc_roc_ci_high: 0.8,
          threshold: 0.3861,
          cpu_latency_mean_ms: 12.34,
        },
        {
          architecture: 'tab_logreg',
          model: 'Logistic regression (tabular)',
          family: 'Tabular',
          status: 'completed',
          auc_roc_estimate: 0.65,
          auc_roc_ci_low: 0.6,
          auc_roc_ci_high: 0.7,
          cpu_latency_mean_ms: 1.25,
        },
      ],
    });
    vi.spyOn(api, 'getReportContext').mockResolvedValue({
      runs: { vit_b_16: '20990101T000000Z_vit_b_16_42' },
      dataset: { images: 10, split: { train: 6, val: 2, test: 2 } },
    });
    renderApp('/admin');
    const table = await screen.findByRole('table');
    expect(within(table).getAllByRole('rowheader', { name: /Logistic regression/ })).toHaveLength(
      1,
    );
    expect(within(table).queryByText('Logistic regression (tabular)')).toBeNull();
    expect(within(table).getByText('20990101T000000Z_vit_b_16_42')).toBeVisible();
    expect(within(table).getByText('0.386')).toBeVisible();
    expect(within(table).getByText(strings.latencyUnit.image)).toBeVisible();
    expect(within(table).getByText(strings.latencyUnit.tabular)).toBeVisible();
    expect(screen.getByText(strings.kpiBestAuc).closest('.kpi')).toHaveTextContent('0.750');
    expect(screen.getByText(strings.kpiDataset).closest('.kpi')).toHaveTextContent(
      'train 6 · val 2 · test 2',
    );
    expect(screen.getByText(strings.registrySampleChip)).toBeVisible();
    await expectNoAxeViolations();
  });
});
