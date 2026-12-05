import type { Outcome } from '../domain/outcome';
import { withSession } from './auth';
import { ApiError, rawRequest, request, toApiError } from './http';

export interface ScreeningModel {
  model_version_id: string;
  version_tag: string;
  architecture: string;
  family: string;
  decision_threshold: number;
  inconclusive_margin: number;
  test_auc_roc: number | null;
  test_recall: number | null;
  is_default: boolean;
  loaded: boolean;
}

export interface Prediction {
  model_version_id: string;
  oscc_probability: number;
  outcome: Outcome;
  inference_ms: number;
  version_tag: string;
  architecture: string;
  decision_threshold: number;
  inconclusive_margin: number;
  patch_count: number;
  tiling_mode: string;
  he_check: { passed: boolean; failed: string[] };
  model_load_ms: number | null;
  explanation_ms: number | null;
  explanation_url: string | null;
}

export interface ScreeningDetail {
  screening: {
    screening_id: string;
    status: 'queued' | 'processing' | 'completed' | 'failed';
    mode: string;
    created_at: string;
    completed_at: string | null;
    error: { error_code: string; message: string; details?: unknown } | null;
  };
  predictions: Prediction[];
}

export const screeningsApi = {
  models: () => withSession(() => request<ScreeningModel[]>('/screenings/models')),
  get: (id: string) =>
    withSession(() => request<ScreeningDetail>(`/screenings/${encodeURIComponent(id)}`)),
  async create(
    file: File,
    modelVersionId: string | null,
  ): Promise<{ screening_id: string; status: string }> {
    const form = new FormData();
    form.append('image', file, file.name);
    form.append('mode', 'primary');
    if (modelVersionId) form.append('model_version_id', modelVersionId);
    return withSession(async () => {
      const response = await rawRequest('/screenings', { method: 'POST', body: form });
      if (!response.ok) throw await toApiError(response);
      return (await response.json()) as { screening_id: string; status: string };
    });
  },
};

export async function waitForScreening(
  id: string,
  onUpdate: (detail: ScreeningDetail) => void,
  signal: AbortSignal,
  intervalMs = 1000,
  maxWaitMs = 300000,
): Promise<ScreeningDetail> {
  const started = Date.now();
  for (;;) {
    if (signal.aborted) throw new ApiError(0, null, 'Cancelled');
    const detail = await screeningsApi.get(id);
    onUpdate(detail);
    if (detail.screening.status === 'completed' || detail.screening.status === 'failed')
      return detail;
    if (Date.now() - started > maxWaitMs)
      throw new ApiError(504, null, 'The screening took too long.');
    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }
}
