import { act, fireEvent, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoAxeViolations } from '../test/render';
import { fyp2Copy } from './copy';
import { PrescriptionsPage } from './PrescriptionsPage';
import { renderPage } from './renderPage';

const copy = fyp2Copy.prescriptions;

function pdfInput(): HTMLInputElement {
  return screen.getByLabelText(copy.pdfChoose);
}

function makeFile(name: string, type: string, size?: number): File {
  const file = new File(['%PDF-1.4'], name, { type });
  if (size !== undefined) Object.defineProperty(file, 'size', { value: size });
  return file;
}

function mockStream() {
  const track = { stop: vi.fn(), kind: 'video' };
  const stream = { getTracks: () => [track] } as unknown as MediaStream;
  return { stream, track };
}

function setCamera(getUserMedia: ReturnType<typeof vi.fn> | undefined, secure = true) {
  Object.defineProperty(window, 'isSecureContext', { value: secure, configurable: true });
  Object.defineProperty(navigator, 'mediaDevices', {
    value: getUserMedia ? { getUserMedia } : undefined,
    configurable: true,
  });
}

beforeEach(() => {
  Object.defineProperty(URL, 'createObjectURL', {
    value: vi.fn(() => 'blob:preview-1'),
    configurable: true,
  });
  Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true });
  vi.spyOn(HTMLMediaElement.prototype, 'play').mockImplementation(() => Promise.resolve());
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(
    () =>
      ({
        drawImage: vi.fn(),
        clearRect: vi.fn(),
      }) as unknown as CanvasRenderingContext2D,
  );
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe('Prescriptions preview: PDF', () => {
  it('shows the FYP-II badge, the local-only note and passes axe', async () => {
    renderPage(<PrescriptionsPage />);
    expect(screen.getAllByTestId('fyp2-badge').length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(copy.localOnly)).toBeVisible();
    await expectNoAxeViolations();
  });

  it('accepts a PDF and previews it in an iframe, then revokes the URL on removal', async () => {
    renderPage(<PrescriptionsPage />);
    fireEvent.change(pdfInput(), {
      target: { files: [makeFile('prescription.pdf', 'application/pdf')] },
    });
    const frame = await screen.findByTitle(copy.pdfPreviewTitle('prescription.pdf'));
    expect(frame.tagName).toBe('IFRAME');
    expect(frame).toHaveAttribute('src', 'blob:preview-1');
    expect(screen.queryByRole('alert')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: copy.pdfRemove }));
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:preview-1');
    expect(screen.queryByTitle(copy.pdfPreviewTitle('prescription.pdf'))).toBeNull();
  });

  it('rejects a file that is not a PDF', () => {
    renderPage(<PrescriptionsPage />);
    fireEvent.change(pdfInput(), { target: { files: [makeFile('photo.png', 'image/png')] } });
    expect(screen.getByRole('alert')).toHaveTextContent(copy.pdfWrongType);
    expect(URL.createObjectURL).not.toHaveBeenCalled();
    expect(pdfInput()).toHaveAttribute('aria-invalid', 'true');
  });

  it('rejects a PDF larger than 10 MB', () => {
    renderPage(<PrescriptionsPage />);
    fireEvent.change(pdfInput(), {
      target: { files: [makeFile('big.pdf', 'application/pdf', 10 * 1024 * 1024 + 1)] },
    });
    expect(screen.getByRole('alert')).toHaveTextContent(copy.pdfTooLarge);
    expect(URL.createObjectURL).not.toHaveBeenCalled();
  });

  it('revokes the preview URL when the page is left', async () => {
    const view = renderPage(<PrescriptionsPage />);
    fireEvent.change(pdfInput(), {
      target: { files: [makeFile('prescription.pdf', 'application/pdf')] },
    });
    await screen.findByTitle(copy.pdfPreviewTitle('prescription.pdf'));
    view.unmount();
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:preview-1');
  });
});

describe('Prescriptions preview: camera', () => {
  it('asks for the camera only on click, previews, captures and stops the stream', async () => {
    const { stream, track } = mockStream();
    const getUserMedia = vi.fn().mockResolvedValue(stream);
    setCamera(getUserMedia);
    renderPage(<PrescriptionsPage />);
    expect(getUserMedia).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: copy.cameraStart }));
    const capture = await screen.findByRole('button', { name: copy.cameraCapture });
    expect(getUserMedia).toHaveBeenCalledWith(expect.objectContaining({ audio: false }));
    const video = screen.getByTestId('camera-preview') as HTMLVideoElement;
    expect(video).toBeVisible();
    expect(video.srcObject).toBe(stream);

    fireEvent.click(capture);
    expect(track.stop).toHaveBeenCalled();
    expect(screen.getByRole('img', { name: copy.cameraCaptured })).toBeVisible();
    expect(screen.getByTestId('camera-preview')).not.toBeVisible();
    expect(screen.getByRole('button', { name: copy.cameraRetake })).toBeVisible();
    await expectNoAxeViolations();
  });

  it('explains a refused permission', async () => {
    const getUserMedia = vi
      .fn()
      .mockRejectedValue(new DOMException('Permission denied', 'NotAllowedError'));
    setCamera(getUserMedia);
    renderPage(<PrescriptionsPage />);
    fireEvent.click(screen.getByRole('button', { name: copy.cameraStart }));
    expect(await screen.findByRole('alert')).toHaveTextContent(copy.cameraDenied);
    expect(screen.getByRole('button', { name: copy.cameraStart })).toBeEnabled();
  });

  it('explains a missing camera', async () => {
    setCamera(vi.fn().mockRejectedValue(new DOMException('none', 'NotFoundError')));
    renderPage(<PrescriptionsPage />);
    fireEvent.click(screen.getByRole('button', { name: copy.cameraStart }));
    expect(await screen.findByRole('alert')).toHaveTextContent(copy.cameraNotFound);
  });

  it('explains an insecure page without asking for permission', () => {
    const getUserMedia = vi.fn();
    setCamera(getUserMedia, false);
    renderPage(<PrescriptionsPage />);
    fireEvent.click(screen.getByRole('button', { name: copy.cameraStart }));
    expect(screen.getByRole('alert')).toHaveTextContent(copy.cameraInsecure);
    expect(getUserMedia).not.toHaveBeenCalled();
  });

  it('explains a browser without camera support', () => {
    setCamera(undefined);
    renderPage(<PrescriptionsPage />);
    fireEvent.click(screen.getByRole('button', { name: copy.cameraStart }));
    expect(screen.getByRole('alert')).toHaveTextContent(copy.cameraUnsupported);
  });

  it('stops the camera tracks when the page is left', async () => {
    const { stream, track } = mockStream();
    setCamera(vi.fn().mockResolvedValue(stream));
    const view = renderPage(<PrescriptionsPage />);
    fireEvent.click(screen.getByRole('button', { name: copy.cameraStart }));
    await screen.findByRole('button', { name: copy.cameraCapture });
    expect(track.stop).not.toHaveBeenCalled();
    act(() => view.unmount());
    await waitFor(() => expect(track.stop).toHaveBeenCalled());
  });
});

describe('Prescriptions preview: extraction', () => {
  it('keeps the extract button disabled with an FYP-II explanation', () => {
    renderPage(<PrescriptionsPage />);
    const button = screen.getByRole('button', { name: copy.extract });
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute('aria-disabled', 'true');
    expect(button).toHaveAccessibleDescription(copy.extractNote);
    expect(button.parentElement).toHaveAttribute('title', copy.extractNote);
  });
});
