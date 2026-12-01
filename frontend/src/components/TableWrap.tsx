import type { ReactNode } from 'react';
import { strings } from '../strings';

export function TableWrap({
  label,
  scroll = false,
  children,
}: {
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
