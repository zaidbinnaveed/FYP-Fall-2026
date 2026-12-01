import { CalendarDays, Clock, Hospital, Lock } from 'lucide-react';
import { PageHeader } from '../components/PageHeader';
import { SourceBadge } from '../components/SourceBadge';
import { demoHospitals } from '../fixtures/hospitals';
import { fyp2Copy } from './copy';
import { Fyp2Banner } from './Fyp2Badge';
import './fyp2.css';

const MORNING = ['09:00', '09:30', '10:00', '10:30', '11:00', '11:30'];
const AFTERNOON = ['14:00', '14:30', '15:00', '15:30', '16:00', '16:30'];
const NOTE_ID = 'appointments-disabled-note';

function SlotGroup({ label, slots }: { label: string; slots: string[] }) {
  return (
    <div className="fyp2-slot-group">
      <p className="fyp2-slot-label">{label}</p>
      <ul className="fyp2-slots">
        {slots.map((slot) => (
          <li key={slot}>
            <button
              type="button"
              className="fyp2-slot"
              disabled
              aria-disabled="true"
              aria-describedby={NOTE_ID}
            >
              {slot}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function AppointmentsPage() {
  const copy = fyp2Copy.appointments;
  return (
    <div className="fyp2">
      <Fyp2Banner />
      <PageHeader
        title={copy.heading}
        documentTitle={`${copy.heading} — ${fyp2Copy.appName}`}
        lead={copy.lead}
      >
        <SourceBadge source="sample" label={fyp2Copy.sampleLayout} />
      </PageHeader>

      <div className="fyp2-locked" id={NOTE_ID} role="note">
        <Lock aria-hidden="true" size={20} className="fyp2-locked-icon" />
        <div>
          <p>
            <strong>{copy.disabledNote}</strong>
          </p>
          <p>{copy.fictionalNote}</p>
        </div>
      </div>

      <div className="fyp2-booking">
        <form
          className="card fyp2-booking-form"
          aria-label={copy.heading}
          onSubmit={(event) => event.preventDefault()}
        >
          <section className="fyp2-step" aria-labelledby="step-facility">
            <h2 id="step-facility" className="fyp2-step-title">
              <span className="fyp2-step-num" aria-hidden="true">
                1
              </span>
              <Hospital aria-hidden="true" size={18} />
              {copy.stepFacility}
            </h2>
            <div className="field">
              <label htmlFor="appointment-facility">{copy.facilityLabel}</label>
              <select
                id="appointment-facility"
                className="input"
                disabled
                aria-disabled="true"
                aria-describedby={NOTE_ID}
                defaultValue=""
              >
                <option value="">{copy.facilityPlaceholder}</option>
                {demoHospitals.map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.name} (fictional)
                  </option>
                ))}
              </select>
            </div>
            <ul className="fyp2-facilities">
              {demoHospitals.map((h) => (
                <li key={h.id}>
                  <span className="fyp2-facility-name">{h.name}</span>
                  <span className="muted small">{h.address}</span>
                </li>
              ))}
            </ul>
          </section>

          <section className="fyp2-step" aria-labelledby="step-date">
            <h2 id="step-date" className="fyp2-step-title">
              <span className="fyp2-step-num" aria-hidden="true">
                2
              </span>
              <CalendarDays aria-hidden="true" size={18} />
              {copy.stepDate}
            </h2>
            <div className="field">
              <label htmlFor="appointment-date">{copy.dateLabel}</label>
              <input
                id="appointment-date"
                type="date"
                className="input fyp2-date"
                disabled
                aria-disabled="true"
                aria-describedby={NOTE_ID}
              />
            </div>
          </section>

          <section className="fyp2-step" aria-labelledby="step-slot">
            <h2 id="step-slot" className="fyp2-step-title">
              <span className="fyp2-step-num" aria-hidden="true">
                3
              </span>
              <Clock aria-hidden="true" size={18} />
              {copy.stepSlot}
            </h2>
            <fieldset className="fyp2-fieldset" disabled aria-describedby="slots-note">
              <legend className="field-label">{copy.slotsLegend}</legend>
              <p id="slots-note" className="muted small">
                {copy.slotsNote}
              </p>
              <SlotGroup label={copy.morning} slots={MORNING} />
              <SlotGroup label={copy.afternoon} slots={AFTERNOON} />
            </fieldset>
          </section>
        </form>

        <aside className="card fyp2-summary" aria-labelledby="booking-summary">
          <h2 id="booking-summary" className="card-title">
            {copy.summaryHeading}
          </h2>
          <p className="muted">{copy.summaryEmpty}</p>
          <button
            type="button"
            className="btn btn--primary btn--block"
            disabled
            aria-disabled="true"
            aria-describedby={NOTE_ID}
          >
            {copy.book}
          </button>
        </aside>
      </div>
    </div>
  );
}
