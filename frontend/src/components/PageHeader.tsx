import type { ReactNode } from 'react';

/** Page title, lead text and optional actions; sets the document title too. */
export function PageHeader({
  title,
  documentTitle,
  lead,
  children,
}: {
  title: string;
  documentTitle: string;
  lead?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <div className="page-header">
      <title>{documentTitle}</title>
      <div>
        <h1>{title}</h1>
        {lead && <p className="lead">{lead}</p>}
      </div>
      {children && <div className="page-header-actions">{children}</div>}
    </div>
  );
}

export function KpiCard({
  label,
  value,
  detail,
  icon,
}: {
  label: string;
  value: ReactNode;
  detail?: ReactNode;
  icon?: ReactNode;
}) {
  return (
    <div className="kpi">
      <div className="kpi-head">
        {icon}
        <p className="kpi-label">{label}</p>
      </div>
      <p className="kpi-value">{value}</p>
      {detail && <p className="kpi-detail">{detail}</p>}
    </div>
  );
}
