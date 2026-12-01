import { CircleCheck, Info, X } from 'lucide-react';
import { useCallback, useMemo, useRef, useState, type ReactNode } from 'react';
import { strings } from '../strings';
import { ToastContext, type ToastTone } from './toastContext';

interface ToastItem {
  id: number;
  message: string;
  tone: ToastTone;
}

/** Short confirmations for user actions. A polite live region announces them to screen readers. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const nextId = useRef(1);

  const dismiss = useCallback((id: number) => {
    setItems((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const show = useCallback(
    (message: string, tone: ToastTone = 'success') => {
      const id = nextId.current++;
      setItems((prev) => [...prev.slice(-2), { id, message, tone }]);
      window.setTimeout(() => dismiss(id), 5000);
    },
    [dismiss],
  );

  const api = useMemo(() => ({ show }), [show]);

  return (
    <ToastContext.Provider value={api}>
      {children}
      <section className="toast-region" aria-label={strings.notificationsLabel} aria-live="polite">
        {items.map((t) => (
          <div key={t.id} className={`toast toast--${t.tone}`}>
            {t.tone === 'success' ? (
              <CircleCheck aria-hidden="true" className="toast-icon" size={18} />
            ) : (
              <Info aria-hidden="true" className="toast-icon" size={18} />
            )}
            <p className="toast-message">{t.message}</p>
            <button
              type="button"
              className="icon-button"
              aria-label={strings.dismiss}
              onClick={() => dismiss(t.id)}
            >
              <X aria-hidden="true" size={16} />
            </button>
          </div>
        ))}
      </section>
    </ToastContext.Provider>
  );
}
