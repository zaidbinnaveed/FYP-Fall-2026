import { BadgeCheck, FlaskConical } from 'lucide-react';
import type { DataSource } from '../api/types';
import { formatPkt } from '../domain/format';
import { strings } from '../strings';

export function SourceBadge({
  source,
  generatedAt = null,
  label,
}: {
  source: DataSource;
  generatedAt?: string | null;
  label?: string;
}) {
  if (source === 'report') {
    return (
      <span className="source source--report" data-source="report">
        <BadgeCheck aria-hidden="true" size={16} />
        <span>
          {strings.sourceReport}
          {generatedAt ? ` — ${strings.reportGeneratedAt(formatPkt(generatedAt))}` : ''}
        </span>
      </span>
    );
  }
  return (
    <span className="source source--sample" data-source="sample">
      <FlaskConical aria-hidden="true" size={16} />
      <span>{label ?? strings.sourceSample}</span>
    </span>
  );
}
