import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { Prediction } from '../api/screenings';
import { classifyOutcome } from '../domain/outcome';
import { strings } from '../strings';
import { SIGNED_IN, envelope, json, mockFetch } from '../test/fetchMock';
import { expectNoAxeViolations, renderApp } from '../test/render';

const t = strings.screening;

const MODELS = [
  {
    model_version_id: 'mv-vit',
    version_tag: '20261130T064249Z_vit_b_16_42',
    architecture: 'vit_b_16',
    family: 'ViT',
    decision_threshold: 0.3861,
    inconclusive_margin: 0.05,
    test_auc_roc: 0.75,
    test_recall: 0.8,
    is_default: true,
    loaded: false,
  },
  {
    model_version_id: 'mv-eff',
    version_tag: '20261130T054545Z_efficientnet_b0_42',
    architecture: 'efficientnet_b0',
    family: 'CNN',
    decision_threshold: 0.3927,
    inconclusive_margin: 0.05,
    test_auc_roc: 0.7,
    test_recall: 0.8,
    is_default: false,
    loaded: false,
  },
];

function prediction(p: number, architecture = 'vit_b_16'): Prediction {
  return {
    model_version_id: architecture === 'vit_b_16' ? 'mv-vit' : 'mv-eff',
    oscc_probability: p,
    outcome: classifyOutcome(p, 0.3861, 0.05),
    inference_ms: 19072,
    version_tag: 'tag',
    architecture,
    decision_threshold: 0.3861,
    inconclusive_margin: 0.05,
    patch_count: 54,
    tiling_mode: 'grid',
    he_check: { passed: true, failed: [] },
    model_load_ms: 5404,
    explanation_ms: 676,
    explanation_url: '/api/v1/screenings/explanations/x.png?expires=1&signature=s',
  };
}

function server(result: { prediction?: Prediction; error?: string }) {
  return mockFetch({
    '/users/me': () => json(200, SIGNED_IN),
    '/screenings/models': () => json(200, MODELS),
    'POST /screenings': () => json(201, { screening_id: 's1', status: 'queued' }),
    '/screenings/s1': () =>
      json(200, {
        screening: {
          screening_id: 's1',
          status: result.error ? 'failed' : 'completed',
          mode: 'primary',
          created_at: '2026-12-01T10:00:00Z',
          completed_at: '2026-12-01T10:00:20Z',
          error: result.error ? { error_code: result.error, message: result.error } : null,
        },
        predictions: result.prediction ? [result.prediction] : [],
      }),
  });
}

function upload() {
  fireEvent.change(screen.getByLabelText(strings.uploadFileLabel), {
    target: { files: [new File(['x'], 'slide.png', { type: 'image/png' })] },
  });
  fireEvent.click(screen.getByRole('button', { name: t.submit }));
}

describe('Screening page (UC-SCR-01, UC-SCR-02) with the real model behind the API', () => {
  it('asks visitors to log in (screenings belong to an account)', async () => {
    mockFetch({});
    renderApp('/screening');
    expect(await screen.findByText(t.loginNeeded)).toBeVisible();
    expect(screen.getByTestId('disclaimer')).toHaveTextContent(strings.disclaimer);
  });

  it('defaults to the SDS-selected model and allows EfficientNet-B0', async () => {
    server({ prediction: prediction(0.9) });
    renderApp('/screening');
    const vit = await screen.findByRole('radio', { name: /ViT-B\/16/ });
    expect(vit).toBeChecked();
    fireEvent.click(screen.getByRole('radio', { name: /EfficientNet-B0/ }));
    expect(screen.getByRole('radio', { name: /EfficientNet-B0/ })).toBeChecked();
    await expectNoAxeViolations();
  });

  it.each([
    [0.9, 'oscc_suspected'],
    [0.4, 'inconclusive'],
    [0.1, 'non_oscc'],
  ] as const)(
    'p = %s shows %s with Appendix B wording, tau to 3 decimals and the time',
    async (p, outcome) => {
      const calls = server({ prediction: prediction(p) });
      renderApp('/screening');
      await screen.findByRole('radio', { name: /ViT-B\/16/ });
      upload();
      const heading = await screen.findByRole('heading', {
        level: 2,
        name: strings.outcomeLabel[outcome],
      });
      expect(heading.querySelector(`svg[data-icon="${outcome}"]`)).not.toBeNull();
      expect(screen.getByTestId('outcome-text')).toHaveTextContent(strings.outcomeText[outcome]);
      expect(screen.getByText(strings.thresholdLabel).nextElementSibling).toHaveTextContent(
        /^0\.386$/,
      );
      expect(screen.getByText(strings.marginLabel).nextElementSibling).toHaveTextContent(
        /^0\.050$/,
      );
      expect(screen.getByTestId('inference-time')).toHaveTextContent('19.1 s');
      expect(screen.getByTestId('disclaimer')).toHaveTextContent(strings.disclaimer);
      expect(screen.getByRole('img', { name: new RegExp(t.explanationHeading) })).toHaveAttribute(
        'src',
        '/api/v1/screenings/explanations/x.png?expires=1&signature=s',
      );
      const post = calls.find((c) => c.init?.method === 'POST' && c.url.endsWith('/screenings'));
      expect((post?.init?.body as FormData).get('model_version_id')).toBe('mv-vit');
      await expectNoAxeViolations();
    },
  );

  it('explains an image that fails the H&E check', async () => {
    server({ error: 'NOT_HE_IMAGE' });
    renderApp('/screening');
    await screen.findByRole('radio', { name: /ViT-B\/16/ });
    upload();
    expect(await screen.findByRole('alert')).toHaveTextContent(t.errors.NOT_HE_IMAGE ?? '');
  });

  it('rejects a wrong file type before uploading (alternate 3a)', async () => {
    const calls = server({ prediction: prediction(0.9) });
    renderApp('/screening');
    await screen.findByRole('radio', { name: /ViT-B\/16/ });
    fireEvent.change(screen.getByLabelText(strings.uploadFileLabel), {
      target: { files: [new File(['x'], 'notes.pdf', { type: 'application/pdf' })] },
    });
    expect(await screen.findByRole('alert')).toHaveTextContent(strings.uploadBadType);
    expect(calls.some((c) => c.init?.method === 'POST')).toBe(false);
  });

  it('says when the model service is down', async () => {
    mockFetch({
      '/users/me': () => json(200, SIGNED_IN),
      '/screenings/models': () => json(200, MODELS),
      'POST /screenings': () => envelope(503, 'SERVICE_UNAVAILABLE'),
    });
    renderApp('/screening');
    await screen.findByRole('radio', { name: /ViT-B\/16/ });
    upload();
    expect(await screen.findByRole('alert')).toHaveTextContent(t.errors.SERVICE_UNAVAILABLE ?? '');
  });

  it('hands the result to the assistant and offers nearest care', async () => {
    server({ prediction: prediction(0.9) });
    renderApp('/screening');
    await screen.findByRole('radio', { name: /ViT-B\/16/ });
    upload();
    await screen.findByTestId('result-card');
    expect(screen.getByRole('link', { name: t.findCare })).toHaveAttribute('href', '/hospitals');
    fireEvent.click(screen.getByRole('button', { name: t.explain }));
    const dialog = await screen.findByRole('dialog', { name: strings.assistant.title });
    await waitFor(() =>
      expect(within(dialog).getByText(strings.assistant.explainPrompt)).toBeVisible(),
    );
  });
});
