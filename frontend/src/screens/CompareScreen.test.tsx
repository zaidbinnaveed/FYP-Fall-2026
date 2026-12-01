import { screen, within } from '@testing-library/react';
import { beforeEach, describe, expect, it } from 'vitest';
import { strings } from '../strings';
import { mockFetch } from '../test/fetchMock';
import { defined, expectNoAxeViolations, renderApp } from '../test/render';

const MODELS = [
  'ResNet50',
  'EfficientNet-B0',
  'DenseNet121',
  'ViT-B/16',
  'Logistic regression',
  'Random forest',
  'Gradient boosting',
];

describe('Research results (UC-SCR-03 benchmark view)', () => {
  beforeEach(() => {
    mockFetch({});
  });

  it('lists image and tabular models once each, grouped, with the source marker', async () => {
    renderApp('/research');
    const table = await screen.findByRole('table');
    for (const name of MODELS) {
      expect(within(table).getAllByRole('rowheader', { name })).toHaveLength(1);
    }
    expect(within(table).getByText(strings.groupImage)).toBeVisible();
    expect(within(table).getByText(strings.groupTabular)).toBeVisible();
    expect(within(table).getByText(strings.sourceSample)).toBeVisible();
    await expectNoAxeViolations();
  });

  it('gives the latency unit on every row (image patch vs feature row)', async () => {
    renderApp('/research');
    const table = await screen.findByRole('table');
    const vit = defined(within(table).getByRole('rowheader', { name: 'ViT-B/16' }).closest('tr'));
    expect(within(vit).getByText(strings.latencyUnit.image)).toBeVisible();
    const rf = defined(
      within(table).getByRole('rowheader', { name: 'Random forest' }).closest('tr'),
    );
    expect(within(rf).getByText(strings.latencyUnit.tabular)).toBeVisible();
  });

  it('draws the AUC chart from the same rows', async () => {
    renderApp('/research');
    expect(
      await screen.findByRole('img', { name: (name) => name.startsWith(strings.chartHeading) }),
    ).toBeVisible();
  });
});
