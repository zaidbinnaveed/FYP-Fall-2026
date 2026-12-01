import { createContext, useContext } from 'react';

export type ToastTone = 'success' | 'info';

export interface ToastApi {
  show(message: string, tone?: ToastTone): void;
}

export const ToastContext = createContext<ToastApi>({ show: () => undefined });

/** Shows a short confirmation (see `ToastProvider`). */
export function useToast(): ToastApi {
  return useContext(ToastContext);
}
