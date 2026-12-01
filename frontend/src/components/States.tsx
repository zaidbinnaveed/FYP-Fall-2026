import { CircleAlert, RefreshCw } from 'lucide-react';
import type { ReactNode } from 'react';
import { strings } from '../strings';

export function Skeleton({
  lines = 3,
  label = strings.loading,
}: {
  lines?: number;
  label?: string;
}) {
  return (
    <div className="skeleton-block" aria-busy="true">
      <span className="visually-hidden">{label}</span>
      {Array.from({ length: lines }, (_, i) => (
        <span key={i} className="skeleton" aria-hidden="true" />
      ))}
    </div>
  );
}

export function ErrorState({ onRetry }: { onRetry?: () => void }) {
  return (
    <div className="state state--error" role="alert">
      <CircleAlert aria-hidden="true" size={20} />
      <p>{strings.loadError}</p>
      {onRetry && (
        <button type="button" className="btn btn--secondary btn--sm" onClick={onRetry}>
          <RefreshCw aria-hidden="true" size={16} />
          {strings.retry}
        </button>
      )}
    </div>
  );
}

export function EmptyState({ icon, children }: { icon?: ReactNode; children: ReactNode }) {
  return (
    <div className="state state--empty" role="status">
      {icon}
      <p>{children}</p>
    </div>
  );
}
