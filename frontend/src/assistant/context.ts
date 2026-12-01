import { createContext, useContext } from 'react';
import type { ScreeningContext } from './client';

export interface AssistantControl {
  screening: ScreeningContext | null;
  setScreening(context: ScreeningContext | null): void;
  open: boolean;
  setOpen(open: boolean): void;
  ask(text: string): void;
  pending: string | null;
  clearPending(): void;
}

export const AssistantContext = createContext<AssistantControl>({
  screening: null,
  setScreening: () => undefined,
  open: false,
  setOpen: () => undefined,
  ask: () => undefined,
  pending: null,
  clearPending: () => undefined,
});

export function useAssistant(): AssistantControl {
  return useContext(AssistantContext);
}
