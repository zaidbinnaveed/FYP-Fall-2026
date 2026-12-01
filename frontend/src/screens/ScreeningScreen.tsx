import { useQuery } from '@tanstack/react-query';
import {
  Check,
  CloudUpload,
  FileImage,
  Hospital,
  Loader2,
  RotateCcw,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { useEffect, useMemo, useRef, useState, type DragEvent, type FormEvent } from 'react';
import { Link } from 'react-router';
import { api } from '../api';
import { ApiError } from '../api/http';
import {
  screeningsApi,
  waitForScreening,
  type Prediction,
  type ScreeningDetail,
} from '../api/screenings';
import { useAssistant } from '../assistant/context';
import { useAuth } from '../auth/context';
import { ConfidenceBand } from '../components/ConfidenceBand';
import { Disclaimer } from '../components/Disclaimer';
import { OutcomeBadge } from '../components/OutcomeBadge';
import { PageHeader } from '../components/PageHeader';
import { SourceBadge } from '../components/SourceBadge';
import { ErrorState, Skeleton } from '../components/States';
import { formatCi, formatNumber } from '../domain/format';
import { ACCEPTED_TYPES, validateUpload } from '../domain/upload';
import { modelName } from '../domain/models';
import { paths } from '../navigation';
import { strings } from '../strings';

const t = strings.screening;

function errorMessage(error: unknown): string {
  const code = error instanceof ApiError ? error.code : null;
  return (code && t.errors[code]) || t.errors.fallback || '';
}

function usePreview(file: File | null): string | null {
  const url = useMemo(() => {
    if (!file || !['image/jpeg', 'image/png'].includes(file.type)) return null;
    if (typeof URL.createObjectURL !== 'function') return null;
    return URL.createObjectURL(file);
  }, [file]);
  useEffect(
    () => () => {
      if (url) URL.revokeObjectURL(url);
    },
    [url],
  );
  return url;
}

function Progress({ detail }: { detail: ScreeningDetail | null }) {
  const status = detail?.screening.status ?? 'queued';
  const active = status === 'queued' ? 1 : 2;
  return (
    <div className="card progress-card" role="status" aria-live="polite">
      <ol className="progress-steps">
        {t.steps.map((label, i) => {
          const state = i < active ? 'done' : i === active ? 'current' : 'todo';
          return (
            <li key={label} className={`progress-step progress-step--${state}`}>
              <span className="progress-dot" aria-hidden="true">
                {state === 'done' ? (
                  <Check size={14} strokeWidth={3} />
                ) : state === 'current' ? (
                  <Loader2 size={14} className="spin" />
                ) : null}
              </span>
              {label}
            </li>
          );
        })}
      </ol>
      <p className="muted small">{t.working}</p>
    </div>
  );
}

function Result({
  prediction,
  preview,
  onReset,
}: {
  prediction: Prediction;
  preview: string | null;
  onReset: () => void;
}) {
  const { ask } = useAssistant();
  const benchmark = useQuery({
    queryKey: ['benchmark'],
    queryFn: () => api.getBenchmark(),
  });
  const row = benchmark.data?.rows.find((r) => r.architecture === prediction.architecture);
  const auc = row ? formatCi(row.auc_roc_estimate, row.auc_roc_ci_low, row.auc_roc_ci_high) : null;
  const cnn = prediction.architecture !== 'vit_b_16';
  return (
    <div className="result-layout">
      <div className="stack">
        <section
          className={`card result-card result-card--${prediction.outcome}`}
          aria-labelledby="outcome-heading"
          data-testid="result-card"
        >
          <div className="result-card-head">
            <h2 id="outcome-heading" className="result-outcome">
              <OutcomeBadge outcome={prediction.outcome} size="lg" />
            </h2>
          </div>
          <p className="outcome-text" data-testid="outcome-text">
            {strings.outcomeText[prediction.outcome]}
          </p>
          <ConfidenceBand
            probability={prediction.oscc_probability}
            tau={prediction.decision_threshold}
            margin={prediction.inconclusive_margin}
            outcome={prediction.outcome}
          />
          <dl className="facts">
            <div>
              <dt>{strings.probabilityLabel}</dt>
              <dd className="num">{prediction.oscc_probability.toFixed(3)}</dd>
            </div>
            <div>
              <dt>{strings.thresholdLabel}</dt>
              <dd className="num">{prediction.decision_threshold.toFixed(3)}</dd>
            </div>
            <div>
              <dt>{strings.marginLabel}</dt>
              <dd className="num">{prediction.inconclusive_margin.toFixed(3)}</dd>
            </div>
            <div>
              <dt>{strings.outcomeRuleLabel}</dt>
              <dd>{strings.outcomeRule[prediction.outcome]}</dd>
            </div>
            <div>
              <dt>{t.modelUsed}</dt>
              <dd>{modelName(prediction.architecture)}</dd>
            </div>
            <div>
              <dt>{t.inferenceTime}</dt>
              <dd className="num" data-testid="inference-time">
                {t.seconds(prediction.inference_ms)}
              </dd>
            </div>
            <div>
              <dt>{t.patches}</dt>
              <dd className="num">{prediction.patch_count}</dd>
            </div>
            <div>
              <dt>{t.heCheck}</dt>
              <dd>{t.hePassed}</dd>
            </div>
          </dl>
          <p className="small muted model-version">
            {strings.modelVersionLabel}: <code>{prediction.version_tag}</code>
          </p>
          {auc && (
            <p className="small">
              {t.testPerformance(auc)} <SourceBadge source={benchmark.data?.source ?? 'sample'} />
            </p>
          )}
        </section>
        <Disclaimer />
      </div>
      <div className="stack">
        <section className="card" aria-labelledby="map-heading">
          <h2 id="map-heading" className="card-title">
            {t.explanationHeading}
          </h2>
          {prediction.explanation_url ? (
            <figure className="map-figure">
              <img
                src={prediction.explanation_url}
                alt={`${t.explanationHeading}: ${cnn ? t.explanationGradcam : t.explanationRollout}`}
                className="map-image"
              />
              <figcaption className="muted small">
                {cnn ? t.explanationGradcam : t.explanationRollout}
              </figcaption>
            </figure>
          ) : (
            <p className="muted">{t.explanationMissing}</p>
          )}
          {preview && (
            <details className="details">
              <summary>{t.original}</summary>
              <img src={preview} alt={t.original} className="map-image" />
            </details>
          )}
        </section>
        <section className="card" aria-labelledby="next-heading">
          <h2 id="next-heading" className="card-title">
            {strings.nextStepsHeading}
          </h2>
          <div className="next-actions">
            <button
              type="button"
              className="btn btn--primary btn--block"
              onClick={() => ask(strings.assistant.explainPrompt)}
            >
              <Sparkles aria-hidden="true" size={18} />
              {t.explain}
            </button>
            <Link className="btn btn--secondary btn--block" to={paths.hospitals}>
              <Hospital aria-hidden="true" size={18} />
              {t.findCare}
            </Link>
            <button type="button" className="btn btn--ghost btn--block" onClick={onReset}>
              <RotateCcw aria-hidden="true" size={18} />
              {t.another}
            </button>
          </div>
        </section>
      </div>
    </div>
  );
}

export function ScreeningScreen() {
  const { user, ready } = useAuth();
  const { setScreening } = useAssistant();
  const models = useQuery({
    queryKey: ['screening-models'],
    queryFn: () => screeningsApi.models(),
    enabled: !!user,
    retry: false,
  });
  const benchmark = useQuery({
    queryKey: ['benchmark'],
    queryFn: () => api.getBenchmark(),
  });
  const [choice, setChoice] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [detail, setDetail] = useState<ScreeningDetail | null>(null);
  const [running, setRunning] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const abortRef = useRef<AbortController | null>(null);
  const preview = usePreview(file);

  useEffect(() => () => abortRef.current?.abort(), []);

  const offered = (models.data ?? [])
    .filter((m) => m.architecture === 'vit_b_16' || m.architecture === 'efficientnet_b0')
    .sort((a, b) => Number(b.is_default) - Number(a.is_default));
  const defaultModel = offered.find((m) => m.is_default) ?? offered[0] ?? null;
  const selected = offered.find((m) => m.model_version_id === choice) ?? defaultModel;
  const prediction =
    detail?.screening.status === 'completed' ? (detail.predictions[0] ?? null) : null;

  useEffect(() => {
    if (prediction) {
      setScreening({
        model: modelName(prediction.architecture),
        outcome: prediction.outcome,
        oscc_probability: prediction.oscc_probability,
        tau: prediction.decision_threshold,
        margin: prediction.inconclusive_margin,
      });
    }
  }, [prediction, setScreening]);

  function choose(next: File | null) {
    setFile(next);
    setDetail(null);
    setError(next ? validateUpload(next) : null);
  }

  function reset() {
    abortRef.current?.abort();
    setDetail(null);
    setRunning(false);
    choose(null);
    if (inputRef.current) inputRef.current.value = '';
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const problem = validateUpload(file);
    setError(problem);
    if (problem || !file) return;
    setRunning(true);
    setDetail(null);
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      const created = await screeningsApi.create(file, selected?.model_version_id ?? null);
      const done = await waitForScreening(created.screening_id, setDetail, controller.signal);
      if (done.screening.status === 'failed') {
        const code = done.screening.error?.error_code ?? '';
        setError(t.errors[code] ?? done.screening.error?.message ?? t.errors.fallback ?? '');
      }
    } catch (err) {
      if (!controller.signal.aborted) setError(errorMessage(err));
    } finally {
      setRunning(false);
    }
  }

  const header = (
    <PageHeader
      title={t.heading}
      documentTitle={`${t.heading} — ${strings.appName}`}
      lead={t.lead}
    />
  );

  if (!ready) return header;
  if (!user) {
    return (
      <>
        {header}
        <section className="card narrow-card center">
          <p>{t.loginNeeded}</p>
          <p className="actions center-actions">
            <Link className="btn btn--primary" to={paths.login}>
              {strings.nav.login}
            </Link>
            <Link className="btn btn--secondary" to={paths.register}>
              {strings.nav.register}
            </Link>
          </p>
        </section>
        <Disclaimer />
      </>
    );
  }

  if (prediction) {
    return (
      <>
        {header}
        <Result prediction={prediction} preview={preview} onReset={reset} />
      </>
    );
  }

  return (
    <>
      {header}
      <div className="upload-layout">
        <form className="card stack" onSubmit={(e) => void onSubmit(e)} noValidate>
          <label htmlFor="upload-file" className="field-label">
            {strings.uploadFileLabel}
          </label>
          <div
            className={`dropzone${dragging ? ' dropzone--active' : ''}${error ? ' dropzone--error' : ''}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e: DragEvent<HTMLDivElement>) => {
              e.preventDefault();
              setDragging(false);
              choose(e.dataTransfer.files[0] ?? null);
            }}
          >
            <input
              ref={inputRef}
              id="upload-file"
              className="dropzone-input"
              type="file"
              accept={ACCEPTED_TYPES.join(',')}
              aria-describedby="upload-hint"
              aria-invalid={error ? true : undefined}
              disabled={running}
              onChange={(e) => choose(e.target.files?.[0] ?? null)}
            />
            <CloudUpload aria-hidden="true" size={36} className="dropzone-icon" />
            <p className="dropzone-title">{strings.dropTitle}</p>
            <p className="dropzone-or" aria-hidden="true">
              {strings.dropOr}
            </p>
            <span className="btn btn--secondary btn--sm" aria-hidden="true">
              {strings.browseFiles}
            </span>
            <p id="upload-hint" className="dropzone-hint">
              {strings.dropHint}
            </p>
          </div>
          {file && (
            <div className="file-row">
              {preview ? (
                <img className="file-preview" src={preview} alt="" />
              ) : (
                <span className="file-preview file-preview--icon" aria-hidden="true">
                  <FileImage size={22} />
                </span>
              )}
              <div className="file-meta">
                <p className="file-name">
                  <span className="visually-hidden">{strings.selectedFile}: </span>
                  {file.name}
                </p>
                <p className="muted small">{strings.fileSize(file.size)}</p>
              </div>
              <button
                type="button"
                className="icon-button"
                aria-label={strings.removeFile}
                onClick={reset}
                disabled={running}
              >
                <Trash2 aria-hidden="true" size={18} />
              </button>
            </div>
          )}
          {error && (
            <p className="field-error" role="alert">
              {error}
            </p>
          )}
          <div>
            <button
              type="submit"
              className="btn btn--primary btn--lg"
              disabled={running || !selected}
            >
              {running ? (
                <Loader2 aria-hidden="true" size={18} className="spin" />
              ) : (
                <Sparkles aria-hidden="true" size={18} />
              )}
              {t.submit}
            </button>
          </div>
        </form>

        <div className="stack">
          <fieldset className="card model-picker">
            <legend className="card-title">{t.modelHeading}</legend>
            {models.isPending ? (
              <Skeleton lines={3} />
            ) : models.isError ? (
              <ErrorState onRetry={() => void models.refetch()} />
            ) : offered.length === 0 ? (
              <p className="field-error">{t.modelsUnavailable}</p>
            ) : (
              offered.map((m) => {
                const row = benchmark.data?.rows.find((r) => r.architecture === m.architecture);
                const latency = formatNumber(row?.cpu_latency_mean_ms, 1);
                return (
                  <label
                    key={m.model_version_id}
                    className={`model-option${selected?.model_version_id === m.model_version_id ? ' model-option--on' : ''}`}
                  >
                    <input
                      type="radio"
                      name="model"
                      value={m.model_version_id}
                      checked={selected?.model_version_id === m.model_version_id}
                      disabled={running}
                      onChange={() => setChoice(m.model_version_id)}
                    />
                    <span className="model-option-body">
                      <span className="model-option-name">{modelName(m.architecture)}</span>
                      <span className="small muted">
                        {m.is_default ? t.modelDefault : t.modelFast}
                      </span>
                      {m.test_auc_roc !== null && (
                        <span className="small">
                          {t.testAuc} {m.test_auc_roc.toFixed(3)}
                        </span>
                      )}
                      {latency && <span className="small muted">{t.cpuPerPatch(latency)}</span>}
                    </span>
                  </label>
                );
              })
            )}
          </fieldset>
          {running && <Progress detail={detail} />}
          <Disclaimer />
        </div>
      </div>
    </>
  );
}
