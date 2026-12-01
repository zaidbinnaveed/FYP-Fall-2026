import { useQuery } from '@tanstack/react-query';
import { ArrowRight, CloudUpload, FileImage, Trash2 } from 'lucide-react';
import { useEffect, useMemo, useRef, useState, type DragEvent, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { api } from '../api';
import { PageHeader } from '../components/PageHeader';
import { ErrorState, Skeleton } from '../components/States';
import { ACCEPTED_TYPES, validateUpload } from '../domain/upload';
import { resultPath } from '../navigation';
import { strings } from '../strings';

/** Object URL for an image preview (browsers cannot preview TIFF, so that shows an icon). */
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

/** UC-SCR-01 (mock): nothing is uploaded; the file name picks a sample case. */
export function UploadScreen() {
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();
  const cases = useQuery({ queryKey: ['sample-cases'], queryFn: () => api.listSampleCases() });
  const preview = usePreview(file);

  function choose(next: File | null) {
    setFile(next);
    // Validate on choose so a wrong type or size is reported before submitting.
    setError(next ? validateUpload(next) : null);
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    choose(event.dataTransfer.files[0] ?? null);
  }

  function clear() {
    choose(null);
    if (inputRef.current) inputRef.current.value = '';
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const problem = validateUpload(file);
    setError(problem);
    if (problem || !file) return;
    await navigate(resultPath(api.caseForFileName(file.name)), {
      state: { fileName: file.name },
    });
  }

  return (
    <>
      <PageHeader
        title={strings.uploadHeading}
        documentTitle={`${strings.uploadHeading} — ${strings.appName}`}
        lead={strings.uploadIntro}
      />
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
            onDrop={onDrop}
          >
            <input
              ref={inputRef}
              id="upload-file"
              className="dropzone-input"
              type="file"
              accept={ACCEPTED_TYPES.join(',')}
              aria-describedby="upload-hint upload-rule"
              aria-invalid={error ? true : undefined}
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
                onClick={clear}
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
          <p id="upload-rule" className="muted small">
            {strings.uploadFileRule}
          </p>
          <div>
            <button type="submit" className="btn btn--primary">
              {strings.uploadSubmit}
              <ArrowRight aria-hidden="true" size={18} />
            </button>
          </div>
        </form>

        <section aria-labelledby="samples-heading" className="samples">
          <h2 id="samples-heading">{strings.samplesHeading}</h2>
          {cases.isPending ? (
            <Skeleton lines={3} />
          ) : cases.isError ? (
            <ErrorState onRetry={() => void cases.refetch()} />
          ) : (
            <ul className="sample-list">
              {(cases.data ?? []).map((c) => (
                <li key={c.id} className="card card--interactive sample-card">
                  <Link to={resultPath(c.id)} className="stretched-link">
                    {strings.sampleChoose(c.title)}
                  </Link>
                  <p className="muted small">{c.description}</p>
                  <ArrowRight aria-hidden="true" size={18} className="sample-arrow" />
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
