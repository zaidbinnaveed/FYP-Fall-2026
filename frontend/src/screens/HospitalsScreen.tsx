import { useQuery } from '@tanstack/react-query';
import { ArrowRight, Building2, MapPin, Navigation, SearchX } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router';
import { api } from '../api';
import type { FacilityType } from '../api/types';
import { PageHeader } from '../components/PageHeader';
import { EmptyState, ErrorState, Skeleton } from '../components/States';
import { useToast } from '../components/toastContext';
import { paths } from '../navigation';
import { strings } from '../strings';

const FACILITY_TYPES = Object.keys(strings.facilityType) as FacilityType[];

/** UC-HOS-01..03 (mock): fictional hospitals, straight-line distances, filter by facility type. */
export function HospitalsScreen() {
  const hospitals = useQuery({ queryKey: ['hospitals'], queryFn: () => api.getHospitals() });
  const [selected, setSelected] = useState<Set<FacilityType>>(new Set(FACILITY_TYPES));
  const toast = useToast();

  function toggle(type: FacilityType) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(type)) next.delete(type);
      else next.add(type);
      return next;
    });
  }

  const visible = (hospitals.data ?? []).filter((h) => selected.has(h.facilityType));

  return (
    <>
      <PageHeader
        title={strings.hospitalsHeading}
        documentTitle={`${strings.hospitalsHeading} — ${strings.appName}`}
        lead={strings.hospitalsDemoNote}
      />

      <div className="toolbar card">
        <p className="toolbar-location">
          <MapPin aria-hidden="true" size={18} />
          {strings.hospitalsLocation}
        </p>
        <fieldset className="chip-group">
          <legend>{strings.facilityFilterLegend}</legend>
          {FACILITY_TYPES.map((type) => (
            <label key={type} className="chip">
              <input type="checkbox" checked={selected.has(type)} onChange={() => toggle(type)} />
              <span>{strings.facilityType[type]}</span>
            </label>
          ))}
        </fieldset>
      </div>
      <p className="muted small">{strings.straightLineNote}</p>

      {hospitals.isPending ? (
        <div className="hospital-grid">
          {[0, 1, 2].map((i) => (
            <div key={i} className="card">
              <Skeleton lines={3} />
            </div>
          ))}
        </div>
      ) : hospitals.isError ? (
        <ErrorState onRetry={() => void hospitals.refetch()} />
      ) : visible.length === 0 ? (
        <EmptyState icon={<SearchX aria-hidden="true" size={28} />}>
          {strings.noHospitals}
        </EmptyState>
      ) : (
        <ul className="hospital-grid" aria-label={strings.hospitalsHeading}>
          {visible.map((h) => (
            <li key={h.id} className="card hospital-card">
              <div className="hospital-head">
                <span className="hospital-icon" aria-hidden="true">
                  <Building2 size={20} />
                </span>
                <h2 className="card-title">{h.name}</h2>
              </div>
              <span className="badge badge--neutral">{strings.facilityType[h.facilityType]}</span>
              <p className="hospital-distance">{strings.distanceLabel(h.distanceKm.toFixed(1))}</p>
              <details className="details">
                <summary>{strings.hospitalDetails}</summary>
                <dl className="facts facts--compact">
                  <div>
                    <dt>{strings.hospitalAddress}</dt>
                    <dd>{h.address}</dd>
                  </div>
                  <div>
                    <dt>{strings.hospitalPhone}</dt>
                    <dd>{strings.phoneNotInDemo}</dd>
                  </div>
                </dl>
              </details>
              <button
                type="button"
                className="btn btn--secondary btn--sm hospital-directions"
                aria-label={`${strings.directions}: ${h.name}`}
                onClick={() => toast.show(strings.directionsToast(h.name), 'info')}
              >
                <Navigation aria-hidden="true" size={16} />
                {strings.directions}
              </button>
            </li>
          ))}
        </ul>
      )}

      <p className="actions">
        <Link className="btn btn--primary" to={paths.support}>
          {strings.continueToSupport}
          <ArrowRight aria-hidden="true" size={18} />
        </Link>
      </p>
    </>
  );
}
