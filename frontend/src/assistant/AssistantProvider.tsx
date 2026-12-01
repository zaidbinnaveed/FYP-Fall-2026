import { useCallback, useMemo, useState, type ReactNode } from 'react';
import type { ScreeningContext } from './client';
import { AssistantContext, type AssistantControl } from './context';

export function AssistantProvider({ children }: { children: ReactNode }) {
  const [screening, setScreening] = useState<ScreeningContext | null>(null);
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState<string | null>(null);
  const ask = useCallback((text: string) => {
    setPending(text);
    setOpen(true);
  }, []);
  const clearPending = useCallback(() => setPending(null), []);
  const value = useMemo<AssistantControl>(
    () => ({ screening, setScreening, open, setOpen, ask, pending, clearPending }),
    [screening, open, ask, pending, clearPending],
  );
  return <AssistantContext.Provider value={value}>{children}</AssistantContext.Provider>;
}
