import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { comingSoon, upcoming } from '../features';
import { api } from '../api';
import { sampleBenchmark } from '../api/report';
import type { Benchmark, ReportContext } from '../api/types';
import { strings } from '../strings';
import { defined, expectNoAxeViolations } from '../test/render';
import { copy } from './copy';
import { LandingPage } from './LandingPage';
import { ResultsSection } from './ResultsSection';

function renderLanding() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: Infinity } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

function renderResults(benchmark: Benchmark, context: ReportContext | null) {
  return render(
    <MemoryRouter>
      <ResultsSection benchmark={benchmark} context={context} />
    </MemoryRouter>,
  );
}

const reportRow = (
  architecture: string,
  model: string,
  family: string,
  auc: [number, number, number],
  recall: number,
) => ({
  architecture,
  model,
  family,
  status: 'ok',
  auc_roc_estimate: auc[0],
  auc_roc_ci_low: auc[1],
  auc_roc_ci_high: auc[2],
  recall_estimate: recall,
});

const report: Benchmark = {
  source: 'report',
  generatedAt: '2026-11-30T13:08:35Z',
  notes: [],
  rows: [
    reportRow('resnet50', 'ResNet50', 'CNN', [0.811, 0.701, 0.902], 0.9),
    reportRow('efficientnet_b0', 'EfficientNet-B0', 'CNN', [0.822, 0.712, 0.913], 0.9),
    reportRow('densenet121', 'DenseNet121', 'CNN', [0.801, 0.691, 0.892], 0.9),
    reportRow('vit_b_16', 'ViT-B/16', 'ViT', [0.833, 0.723, 0.924], 0.9),
    reportRow('tab_logreg', 'Logistic regression (tabular)', 'Tabular', [0.611, 0.5, 0.7], 0.8),
    reportRow('tab_random_forest', 'Random forest (tabular)', 'Tabular', [0.622, 0.51, 0.71], 0.8),
    reportRow(
      'tab_gradient_boosting',
      'Gradient boosting (tabular)',
      'Tabular',
      [0.633, 0.52, 0.72],
      0.8,
    ),
  ],
};

const context: ReportContext = {
  runs: {},
  dataset: { images: 1234, split: { train: 800, val: 200, test: 234 } },
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe('LandingPage', () => {
  it('renders the hero CTAs with the right routes', async () => {
    renderLanding();
    const hero = defined(document.getElementById('top'));
    expect(within(hero).getByRole('heading', { level: 1 })).toHaveTextContent(
      copy.hero.titleLines.join(' '),
    );
    expect(within(hero).getByRole('link', { name: 'Start Image Screening' })).toHaveAttribute(
      'href',
      '/screening',
    );
    expect(within(hero).getByRole('link', { name: 'Explore Research' })).toHaveAttribute(
      'href',
      '/research',
    );
    expect(within(hero).getByText(copy.prototypeLine)).toBeInTheDocument();
    await screen.findByText(strings.sourceSample);
  });

  it('shows the disclaimer verbatim and dedicated upcoming service links', async () => {
    renderLanding();
    expect(screen.getByText(strings.disclaimer)).toBeInTheDocument();
    const features = defined(document.getElementById('features'));
    expect(within(features).getAllByText(comingSoon).length).toBeGreaterThanOrEqual(
      upcoming.length,
    );
    for (const item of upcoming) {
      expect(within(features).getByRole('link', { name: item.label })).toHaveAttribute(
        'href',
        item.path,
      );
    }
    await screen.findByText(strings.sourceSample);
  });

  it('uses a professional footer and removes the team section', async () => {
    renderLanding();
    expect(document.getElementById('team')).toBeNull();
    expect(
      within(screen.getByRole('contentinfo')).getByRole('link', { name: 'Contact Us' }),
    ).toHaveAttribute('href', '/contact');
    await screen.findByText(strings.sourceSample);
  });

  it('falls back to the sample marker when no report is synced', async () => {
    renderLanding();
    const results = defined(document.getElementById('results'));
    expect(await within(results).findByText(strings.sourceSample)).toBeInTheDocument();
    expect(within(results).getByText(copy.results.sampleNote)).toBeInTheDocument();
    expect(within(results).getByText(copy.results.datasetUnavailable)).toBeInTheDocument();
    expect(within(results).queryByText(copy.results.selected)).toBeNull();
  });

  it('uses the synced report through the API', async () => {
    vi.spyOn(api, 'getBenchmark').mockResolvedValue(report);
    vi.spyOn(api, 'getReportContext').mockResolvedValue(context);
    renderLanding();
    const results = defined(document.getElementById('results'));
    expect(await within(results).findByText(strings.sourceReport, { exact: false })).toBeVisible();
    expect(within(results).getByText('0.833 [0.723, 0.924]')).toBeInTheDocument();
    expect(within(results).getAllByText('1,234').length).toBeGreaterThan(0);
  });

  it('opens and closes the mobile menu sheet', async () => {
    renderLanding();
    fireEvent.click(screen.getByRole('button', { name: copy.nav.open }));
    const sheet = screen.getByRole('dialog', { name: copy.nav.sheet });
    expect(within(sheet).getByRole('link', { name: 'Research & Insights' })).toHaveAttribute(
      'href',
      '/research',
    );
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(screen.queryByRole('dialog')).toBeNull();
    await screen.findByText(strings.sourceSample);
  });

  it('has no axe violations', async () => {
    renderLanding();
    await screen.findByText(strings.sourceSample);
    await expectNoAxeViolations();
  });
});

describe('ResultsSection', () => {
  it('shows report numbers, highlights the selected model and states significance', () => {
    renderResults(report, context);
    const tables = screen.getAllByRole('table');
    expect(tables).toHaveLength(2);
    const [image, tabular] = tables;
    for (const name of ['ResNet50', 'EfficientNet-B0', 'DenseNet121', 'ViT-B/16']) {
      expect(within(defined(image)).getByText(name)).toBeInTheDocument();
    }
    for (const name of ['Logistic regression', 'Random forest', 'Gradient boosting']) {
      expect(within(defined(tabular)).getByText(name)).toBeInTheDocument();
    }
    expect(within(defined(image)).getByText('0.822 [0.712, 0.913]')).toBeInTheDocument();
    expect(within(defined(tabular)).getByText('0.611 [0.500, 0.700]')).toBeInTheDocument();
    const vit = within(defined(image)).getByText('ViT-B/16').closest('tr');
    expect(within(defined(vit)).getByText(copy.results.selected)).toBeInTheDocument();
    const effnet = within(defined(image)).getByText('EfficientNet-B0').closest('tr');
    expect(within(defined(effnet)).getByText(copy.results.runnerUp)).toBeInTheDocument();
    expect(screen.getByText(copy.results.selectionSignificance)).toBeInTheDocument();
    expect(screen.getByText(strings.sourceReport, { exact: false })).toBeInTheDocument();
    expect(screen.queryByText(strings.sourceSample)).toBeNull();
    expect(screen.getAllByText('234').length).toBeGreaterThan(0);
  });

  it('shows the sample marker and no selection claim for sample data', () => {
    renderResults(sampleBenchmark(), null);
    expect(screen.getByText(strings.sourceSample)).toBeInTheDocument();
    expect(screen.queryByText(copy.results.selectionSignificance)).toBeNull();
    expect(screen.queryByText(copy.results.selected)).toBeNull();
    expect(screen.getByText(copy.results.datasetUnavailable)).toBeInTheDocument();
  });

  it('says "not yet run" instead of a number for rows without metrics', () => {
    renderResults(
      {
        ...report,
        rows: [
          { architecture: 'vit_b_16', model: 'ViT-B/16', family: 'ViT', status: 'not yet run' },
        ],
      },
      null,
    );
    expect(screen.getByText(copy.results.notYetRun)).toBeInTheDocument();
  });
});
