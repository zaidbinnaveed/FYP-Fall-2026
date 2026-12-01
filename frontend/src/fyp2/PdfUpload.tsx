import { FileText, FileUp, X } from 'lucide-react';
import { useEffect, useId, useState, type ChangeEvent } from 'react';
import { useToast } from '../components/toastContext';
import { fyp2Copy } from './copy';
import { checkPdf, formatMegabytes } from './media';

interface Preview {
  name: string;
  size: number;
  url: string;
}

export function PdfUpload() {
  const copy = fyp2Copy.prescriptions;
  const toast = useToast();
  const inputId = useId();
  const hintId = useId();
  const errorId = useId();
  const [preview, setPreview] = useState<Preview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!preview) return undefined;
    return () => URL.revokeObjectURL(preview.url);
  }, [preview]);

  function onChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    const check = checkPdf(file);
    if (!check.ok) {
      setError(check.message);
      return;
    }
    setError(null);
    setPreview({ name: file.name, size: file.size, url: URL.createObjectURL(file) });
    toast.show(copy.pdfReady, 'success');
  }

  return (
    <div className="stack">
      <div className={`dropzone fyp2-dropzone${error ? ' dropzone--error' : ''}`}>
        <FileUp aria-hidden="true" size={28} className="dropzone-icon" />
        <label htmlFor={inputId} className="dropzone-title">
          {copy.pdfChoose}
        </label>
        <p className="dropzone-or">{copy.pdfOr}</p>
        <p id={hintId} className="dropzone-hint">
          {copy.pdfHint}
        </p>
        <input
          id={inputId}
          type="file"
          accept="application/pdf,.pdf"
          className="dropzone-input"
          aria-describedby={error ? `${hintId} ${errorId}` : hintId}
          aria-invalid={error ? true : undefined}
          onChange={onChange}
        />
      </div>
      {error && (
        <p id={errorId} className="field-error" role="alert">
          {error}
        </p>
      )}
      {preview && (
        <div className="fyp2-pdf">
          <div className="file-row">
            <span className="file-preview file-preview--icon" aria-hidden="true">
              <FileText size={20} />
            </span>
            <div className="file-meta">
              <p className="file-name">{preview.name}</p>
              <p className="muted small">{formatMegabytes(preview.size)}</p>
            </div>
            <button
              type="button"
              className="btn btn--ghost btn--sm"
              onClick={() => setPreview(null)}
            >
              <X aria-hidden="true" size={16} />
              {copy.pdfRemove}
            </button>
          </div>
          <iframe
            className="fyp2-pdf-frame"
            src={preview.url}
            title={copy.pdfPreviewTitle(preview.name)}
          />
          <p className="muted small">
            {copy.pdfFallback}{' '}
            <a href={preview.url} target="_blank" rel="noreferrer">
              {copy.pdfOpen}
            </a>
          </p>
        </div>
      )}
    </div>
  );
}
