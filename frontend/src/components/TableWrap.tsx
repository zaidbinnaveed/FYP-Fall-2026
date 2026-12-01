import type { ReactNode } from 'react';
import { strings } from '../strings';

/**
 * Scroll container for wide tables. It is a labelled, focusable region so keyboard users can
 * scroll it (axe `scrollable-region-focusable`).
 */
export function TableWrap({
  label,
  scroll = false,
  children,
}: {
  /** Name of the table; the region is announced as "<label>, scrollable table". */
  label: string;
  scroll?: boolean;
  children: ReactNode;
}) {
  return (
    <div
      className={scroll ? 'table-wrap table-wrap--scroll' : 'table-wrap'}
      role="region"
      aria-label={strings.tableRegion(label)}
      tabIndex={0}
    >
      {children}
    </div>
  );
}
