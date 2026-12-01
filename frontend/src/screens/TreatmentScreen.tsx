import { useQuery } from '@tanstack/react-query';
import { AlarmClock, Check, Plus, SkipForward } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { api } from '../api';
import type { PlanEntry, Reminder, ReminderStatus } from '../api/types';
import { Disclaimer } from '../components/Disclaimer';
import { TableWrap } from '../components/TableWrap';
import { PageHeader } from '../components/PageHeader';
import { SourceBadge } from '../components/SourceBadge';
import { ErrorState, Skeleton } from '../components/States';
import { useToast } from '../components/toastContext';
import { strings } from '../strings';

const STATUS_TONE: Record<ReminderStatus, string> = {
  scheduled: 'neutral',
  taken: 'success',
  skipped: 'muted',
  snoozed: 'warning',
  missed: 'danger',
};

/** UC-MED-01..03 (mock): the plan only repeats what the user entered; no dose advice. */
export function TreatmentScreen() {
  const plan = useQuery({ queryKey: ['plan'], queryFn: () => api.getTreatmentPlan() });
  const reminders = useQuery({ queryKey: ['reminders'], queryFn: () => api.getReminders() });
  const adherence = useQuery({ queryKey: ['adherence'], queryFn: () => api.getAdherence() });
  const toast = useToast();

  const [added, setAdded] = useState<PlanEntry[]>([]);
  const [statusById, setStatusById] = useState<Record<string, ReminderStatus>>({});
  const [medicine, setMedicine] = useState('');
  const [dose, setDose] = useState('');
  const [time, setTime] = useState('');
  const [error, setError] = useState<string | null>(null);

  const entries = [...(plan.data ?? []), ...added];
  const allReminders: Reminder[] = [
    ...(reminders.data ?? []),
    ...added.flatMap((e) =>
      e.times.map((t) => ({
        id: `${e.id}-${t}`,
        entryId: e.id,
        time: t,
        status: 'scheduled' as const,
      })),
    ),
  ].sort((a, b) => a.time.localeCompare(b.time));

  function onAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!medicine.trim() || !dose.trim() || !time) {
      setError(strings.entryMissing);
      return;
    }
    setError(null);
    const name = medicine.trim();
    setAdded((prev) => [
      ...prev,
      { id: `added-${prev.length + 1}`, medicine: name, doseAsEntered: dose.trim(), times: [time] },
    ]);
    toast.show(strings.toastAdded(name));
    setMedicine('');
    setDose('');
    setTime('');
  }

  const medicineName = (entryId: string) =>
    entries.find((e) => e.id === entryId)?.medicine ?? entryId;

  const pct =
    adherence.data && adherence.data.total > 0
      ? Math.round((adherence.data.taken / adherence.data.total) * 100)
      : null;

  return (
    <>
      <PageHeader
        title={strings.treatmentHeading}
        documentTitle={`${strings.treatmentHeading} — ${strings.appName}`}
        lead={<span>{strings.treatmentNote}</span>}
      />
      <Disclaimer />

      <div className="treatment-layout">
        <div className="stack">
          <section aria-labelledby="reminders-heading" className="card section">
            <div className="section-head">
              <h2 id="reminders-heading" className="card-title">
                {strings.remindersHeading}
              </h2>
            </div>
            {reminders.isError ? (
              <ErrorState onRetry={() => void reminders.refetch()} />
            ) : reminders.isPending ? (
              <Skeleton lines={3} />
            ) : (
              <TableWrap label={strings.remindersHeading}>
                <table className="table schedule">
                  <thead>
                    <tr>
                      <th scope="col">{strings.colTime}</th>
                      <th scope="col">{strings.colMedicine}</th>
                      <th scope="col">{strings.colStatus}</th>
                      <th scope="col">
                        <span className="visually-hidden">{strings.colAction}</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {allReminders.map((r) => {
                      const status = statusById[r.id] ?? r.status;
                      const name = medicineName(r.entryId);
                      const set = (s: ReminderStatus) => {
                        setStatusById((prev) => ({ ...prev, [r.id]: s }));
                        toast.show(strings.toastStatus(strings.reminderStatus[s], name, r.time));
                      };
                      const open = status === 'scheduled' || status === 'snoozed';
                      return (
                        <tr key={r.id}>
                          <td className="time">{r.time}</td>
                          <th scope="row">{name}</th>
                          <td>
                            <span className={`badge badge--${STATUS_TONE[status]}`}>
                              {strings.reminderStatus[status]}
                            </span>
                          </td>
                          <td className="row-actions-cell">
                            {open && (
                              <span className="row-actions">
                                <button
                                  type="button"
                                  className="btn btn--secondary btn--sm"
                                  aria-label={`${strings.markTaken}: ${name} ${r.time}`}
                                  onClick={() => set('taken')}
                                >
                                  <Check aria-hidden="true" size={16} />
                                  {strings.markTaken}
                                </button>
                                <button
                                  type="button"
                                  className="btn btn--ghost btn--sm"
                                  aria-label={`${strings.snooze}: ${name} ${r.time}`}
                                  onClick={() => set('snoozed')}
                                >
                                  <AlarmClock aria-hidden="true" size={16} />
                                  {strings.snooze}
                                </button>
                                <button
                                  type="button"
                                  className="btn btn--ghost btn--sm"
                                  aria-label={`${strings.skip}: ${name} ${r.time}`}
                                  onClick={() => set('skipped')}
                                >
                                  <SkipForward aria-hidden="true" size={16} />
                                  {strings.skip}
                                </button>
                              </span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </TableWrap>
            )}
          </section>

          <section aria-labelledby="plan-heading" className="card section">
            <div className="section-head">
              <h2 id="plan-heading" className="card-title">
                {strings.planHeading}
              </h2>
            </div>
            {plan.isError ? (
              <ErrorState onRetry={() => void plan.refetch()} />
            ) : (
              <TableWrap label={strings.planHeading}>
                <table className="table">
                  <thead>
                    <tr>
                      <th scope="col">{strings.colMedicine}</th>
                      <th scope="col">{strings.colDose}</th>
                      <th scope="col">{strings.colTimes}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {entries.map((e) => (
                      <tr key={e.id}>
                        <th scope="row">{e.medicine}</th>
                        <td>
                          {e.doseAsEntered}{' '}
                          <span className="muted small">({strings.enteredByUser})</span>
                        </td>
                        <td className="time">{e.times.join(', ')}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableWrap>
            )}
          </section>
        </div>

        <div className="stack">
          <section aria-labelledby="add-heading" className="card">
            <h2 id="add-heading" className="card-title">
              {strings.addEntry}
            </h2>
            <form className="stack" onSubmit={onAdd} noValidate>
              <div className="field">
                <label htmlFor="plan-medicine">{strings.medicineLabel}</label>
                <input
                  id="plan-medicine"
                  className="input"
                  type="text"
                  value={medicine}
                  onChange={(e) => setMedicine(e.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="plan-dose">{strings.doseLabel}</label>
                <input
                  id="plan-dose"
                  className="input"
                  type="text"
                  value={dose}
                  onChange={(e) => setDose(e.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="plan-time">{strings.timeLabel}</label>
                <input
                  id="plan-time"
                  className="input"
                  type="time"
                  value={time}
                  onChange={(e) => setTime(e.target.value)}
                />
              </div>
              {error && (
                <p className="field-error" role="alert">
                  {error}
                </p>
              )}
              <button type="submit" className="btn btn--primary btn--block">
                <Plus aria-hidden="true" size={18} />
                {strings.addEntry}
              </button>
            </form>
          </section>

          <section aria-labelledby="adherence-heading" className="card">
            <div className="section-head">
              <h2 id="adherence-heading" className="card-title">
                {strings.adherenceHeading}
              </h2>
            </div>
            <SourceBadge source="sample" />
            {adherence.isError ? (
              <ErrorState onRetry={() => void adherence.refetch()} />
            ) : adherence.data && pct !== null ? (
              <div className="adherence">
                <div className="meter" aria-hidden="true">
                  <span className="meter-fill" style={{ width: `${pct}%` }} />
                </div>
                <p className="adherence-pct">{strings.adherencePercent(pct)}</p>
                <p>{strings.adherenceSummary(adherence.data.taken, adherence.data.total)}</p>
              </div>
            ) : (
              <Skeleton lines={2} />
            )}
          </section>
        </div>
      </div>
    </>
  );
}
