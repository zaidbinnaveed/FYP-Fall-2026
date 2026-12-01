import { Camera, CameraOff, RotateCcw, Trash2 } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { fyp2Copy } from './copy';
import { cameraProblemMessage, classifyCameraError, stopStream, type CameraProblem } from './media';

type Phase = 'idle' | 'starting' | 'live' | 'captured';

const FALLBACK_WIDTH = 1280;
const FALLBACK_HEIGHT = 720;

export function CameraScan() {
  const copy = fyp2Copy.prescriptions;
  const [phase, setPhase] = useState<Phase>('idle');
  const [problem, setProblem] = useState<CameraProblem | null>(null);
  const [hasPhoto, setHasPhoto] = useState(false);
  const streamRef = useRef<MediaStream | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    return () => {
      stopStream(streamRef.current);
      streamRef.current = null;
    };
  }, []);

  useEffect(() => {
    const video = videoRef.current;
    if (phase !== 'live' || !video || !streamRef.current) return;
    video.srcObject = streamRef.current;
    const playing = video.play();
    if (playing) playing.catch(() => undefined);
  }, [phase]);

  function release() {
    stopStream(streamRef.current);
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
  }

  async function start() {
    setProblem(null);
    if (!window.isSecureContext) {
      setProblem('insecure');
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setProblem('unsupported');
      return;
    }
    setPhase('starting');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false,
      });
      streamRef.current = stream;
      setPhase('live');
    } catch (error) {
      setProblem(classifyCameraError(error));
      setPhase(hasPhoto ? 'captured' : 'idle');
    }
  }

  function capture() {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas) return;
    canvas.width = video.videoWidth || FALLBACK_WIDTH;
    canvas.height = video.videoHeight || FALLBACK_HEIGHT;
    canvas.getContext('2d')?.drawImage(video, 0, 0, canvas.width, canvas.height);
    release();
    setHasPhoto(true);
    setPhase('captured');
  }

  function stop() {
    release();
    setPhase(hasPhoto ? 'captured' : 'idle');
  }

  function discard() {
    const canvas = canvasRef.current;
    canvas?.getContext('2d')?.clearRect(0, 0, canvas.width, canvas.height);
    setHasPhoto(false);
    setPhase('idle');
  }

  const live = phase === 'live';

  return (
    <div className="stack">
      <p className="muted">{copy.cameraIntro}</p>
      <div className="fyp2-camera" data-phase={phase}>
        <video
          ref={videoRef}
          className="fyp2-camera-video"
          hidden={!live}
          muted
          playsInline
          aria-label={copy.cameraLive}
          data-testid="camera-preview"
        />
        <canvas
          ref={canvasRef}
          className="fyp2-camera-canvas"
          hidden={!(hasPhoto && !live)}
          role="img"
          aria-label={copy.cameraCaptured}
          data-testid="camera-capture"
        />
        {!live && !hasPhoto && (
          <div className="fyp2-camera-empty" aria-hidden="true">
            <Camera size={36} />
          </div>
        )}
      </div>
      <p className="visually-hidden" role="status">
        {phase === 'starting' ? copy.cameraStarting : ''}
        {phase === 'captured' && hasPhoto ? copy.cameraCapturedNote : ''}
      </p>
      {problem && (
        <p className="field-error" role="alert">
          {cameraProblemMessage(problem)}
        </p>
      )}
      <div className="fyp2-actions">
        {live ? (
          <>
            <button type="button" className="btn btn--primary" onClick={capture}>
              <Camera aria-hidden="true" size={16} />
              {copy.cameraCapture}
            </button>
            <button type="button" className="btn btn--secondary" onClick={stop}>
              <CameraOff aria-hidden="true" size={16} />
              {copy.cameraStop}
            </button>
          </>
        ) : (
          <button
            type="button"
            className="btn btn--primary"
            onClick={start}
            disabled={phase === 'starting'}
          >
            {hasPhoto ? (
              <RotateCcw aria-hidden="true" size={16} />
            ) : (
              <Camera aria-hidden="true" size={16} />
            )}
            {phase === 'starting'
              ? copy.cameraStarting
              : hasPhoto
                ? copy.cameraRetake
                : copy.cameraStart}
          </button>
        )}
        {hasPhoto && !live && (
          <button type="button" className="btn btn--ghost" onClick={discard}>
            <Trash2 aria-hidden="true" size={16} />
            {copy.cameraClear}
          </button>
        )}
      </div>
    </div>
  );
}
