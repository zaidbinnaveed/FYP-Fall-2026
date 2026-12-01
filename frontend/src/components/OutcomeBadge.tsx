import { CircleCheck, CircleHelp, TriangleAlert } from 'lucide-react';
import type { Outcome } from '../domain/outcome';
import { strings } from '../strings';

/** Decorative icon; the meaning is always carried by the visible text label next to it. */
export function OutcomeIcon({ outcome, size = 20 }: { outcome: Outcome; size?: number }) {
  const common = {
    size,
    'aria-hidden': true,
    focusable: false,
    className: 'outcome-icon',
    'data-icon': outcome,
    strokeWidth: 2.25,
  } as const;
  switch (outcome) {
    case 'oscc_suspected':
      return <TriangleAlert {...common} />;
    case 'inconclusive':
      return <CircleHelp {...common} />;
    case 'non_oscc':
      return <CircleCheck {...common} />;
  }
}

/** Outcome shown as icon + text label (never colour alone). */
export function OutcomeBadge({
  outcome,
  size = 'md',
}: {
  outcome: Outcome;
  size?: 'sm' | 'md' | 'lg';
}) {
  const iconSize = size === 'lg' ? 28 : size === 'sm' ? 16 : 20;
  return (
    <span className={`outcome outcome--${outcome} outcome--${size}`}>
      <OutcomeIcon outcome={outcome} size={iconSize} />
      <span className="outcome-label">{strings.outcomeLabel[outcome]}</span>
    </span>
  );
}
