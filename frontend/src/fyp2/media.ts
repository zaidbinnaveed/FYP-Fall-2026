import { fyp2Copy } from './copy';

export const MAX_PDF_BYTES = 10 * 1024 * 1024;

export type PdfCheck = { ok: true } | { ok: false; message: string };

export function checkPdf(file: File): PdfCheck {
  const isPdf = file.type === 'application/pdf' || (file.type === '' && /\.pdf$/i.test(file.name));
  if (!isPdf) return { ok: false, message: fyp2Copy.prescriptions.pdfWrongType };
  if (file.size > MAX_PDF_BYTES) return { ok: false, message: fyp2Copy.prescriptions.pdfTooLarge };
  return { ok: true };
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export type CameraProblem = 'denied' | 'notFound' | 'inUse' | 'insecure' | 'unsupported' | 'failed';

export function cameraProblemMessage(problem: CameraProblem): string {
  const copy = fyp2Copy.prescriptions;
  const messages: Record<CameraProblem, string> = {
    denied: copy.cameraDenied,
    notFound: copy.cameraNotFound,
    inUse: copy.cameraInUse,
    insecure: copy.cameraInsecure,
    unsupported: copy.cameraUnsupported,
    failed: copy.cameraFailed,
  };
  return messages[problem];
}

export function classifyCameraError(error: unknown): CameraProblem {
  const name = error instanceof Error || error instanceof DOMException ? error.name : '';
  if (name === 'NotAllowedError' || name === 'SecurityError' || name === 'PermissionDeniedError') {
    return 'denied';
  }
  if (
    name === 'NotFoundError' ||
    name === 'OverconstrainedError' ||
    name === 'DevicesNotFoundError'
  ) {
    return 'notFound';
  }
  if (name === 'NotReadableError' || name === 'TrackStartError' || name === 'AbortError') {
    return 'inUse';
  }
  return 'failed';
}

export function stopStream(stream: MediaStream | null): void {
  stream?.getTracks().forEach((track) => track.stop());
}
