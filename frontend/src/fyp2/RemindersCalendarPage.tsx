import { BellRing, ChevronLeft, ChevronRight, Mail } from 'lucide-react';
import { useMemo, useState } from 'react';
import { Link } from 'react-router';
import { PageHeader } from '../components/PageHeader';
import { SourceBadge } from '../components/SourceBadge';
import { examplePlan } from '../fixtures/treatment';
import {
  addDays,
  addMonths,
  dailyReminders,
  dayId,
  formatLongDate,
  formatMonthTitle,
  formatShortDate,
  formatWeekday,
  formatWeekTitle,
  monthGrid,
  sameDay,
  todayInPkt,
  weekdayHeaders,
  weekOf,
  type DailyReminder,
  type DayKey,
} from './calendar';
import { fyp2Copy } from './copy';
import { Fyp2Badge, Fyp2Banner } from './Fyp2Badge';
import './fyp2.css';

type View = 'month' | 'week';

function Chip({ reminder }: { reminder: DailyReminder }) {
  return (
    <li className={`fyp2-chip fyp2-tone-${reminder.tone}`}>
      <span className="fyp2-chip-letter" aria-hidden="true">
        {reminder.letter}
      </span>
      <span className="fyp2-chip-time">{reminder.time}</span>
      <span className="visually-hidden">{reminder.medicine}</span>
    </li>
  );
}

function MonthView({
  anchor,
  today,
  reminders,
  titleId,
}: {
  anchor: DayKey;
  today: DayKey;
  reminders: DailyReminder[];
  titleId: string;
}) {
  const weeks = monthGrid(anchor.y, anchor.m);
  const headers = weekdayHeaders();
  return (
    <table className="fyp2-month" aria-labelledby={titleId}>
      <thead>
        <tr>
          {headers.map((h) => (
            <th key={h.long} scope="col">
              <abbr title={h.long}>{h.short}</abbr>
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {weeks.map((week) => (
          <tr key={week.map(dayId).join()}>
            {week.map((day) => {
              const isToday = sameDay(day, today);
              const classes = [
                'fyp2-day',
                day.inMonth ? '' : 'fyp2-day--outside',
                isToday ? 'fyp2-day--today' : '',
              ]
                .filter(Boolean)
                .join(' ');
              return (
                <td
                  key={dayId(day)}
                  className={classes}
                  aria-current={isToday ? 'date' : undefined}
                  data-date={dayId(day)}
                >
                  <span className="fyp2-day-num">
                    <span aria-hidden="true">{day.d}</span>
                    <span className="visually-hidden">{formatLongDate(day)}</span>
                  </span>
                  {isToday && <span className="fyp2-today-tag">{fyp2Copy.reminders.today}</span>}
                  {day.inMonth && (
                    <ul className="fyp2-chips">
                      {reminders.map((r) => (
                        <Chip key={r.key} reminder={r} />
                      ))}
                    </ul>
                  )}
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function WeekView({
  days,
  today,
  reminders,
}: {
  days: DayKey[];
  today: DayKey;
  reminders: DailyReminder[];
}) {
  const copy = fyp2Copy.reminders;
  return (
    <ol className="fyp2-week">
      {days.map((day) => {
        const isToday = sameDay(day, today);
        return (
          <li
            key={dayId(day)}
            className={`fyp2-week-day${isToday ? ' fyp2-day--today' : ''}`}
            aria-current={isToday ? 'date' : undefined}
            data-date={dayId(day)}
          >
            <h3 className="fyp2-week-head">
              <span className="fyp2-week-name">{formatWeekday(day)}</span>
              <span>{formatShortDate(day)}</span>
              <span className="visually-hidden">, {formatLongDate(day)}</span>
              {isToday && <span className="fyp2-today-tag">{copy.today}</span>}
            </h3>
            <p className="muted small">{copy.remindersCount(reminders.length)}</p>
            <ul className="fyp2-week-list">
              {reminders.map((r) => (
                <li key={r.key} className={`fyp2-week-item fyp2-tone-${r.tone}`}>
                  <span className="fyp2-chip-letter" aria-hidden="true">
                    {r.letter}
                  </span>
                  <span>
                    <span className="fyp2-week-time">{r.time}</span>
                    <span className="fyp2-week-med">{r.medicine}</span>
                    <span className="muted small">{r.doseAsEntered}</span>
                  </span>
                </li>
              ))}
            </ul>
          </li>
        );
      })}
    </ol>
  );
}

export function RemindersCalendarPage({ today: todayProp }: { today?: DayKey }) {
  const copy = fyp2Copy.reminders;
  const today = useMemo(() => todayProp ?? todayInPkt(), [todayProp]);
  const [view, setView] = useState<View>('month');
  const [anchor, setAnchor] = useState<DayKey>(today);
  const reminders = useMemo(() => dailyReminders(examplePlan), []);
  const week = weekOf(anchor);
  const title = view === 'month' ? formatMonthTitle(anchor) : formatWeekTitle(week);
  const unit = view === 'month' ? 'month' : 'week';

  function shift(step: number) {
    setAnchor((current) =>
      view === 'month' ? addMonths(current, step) : addDays(current, step * 7),
    );
  }

  function switchView(next: View) {
    setView(next);
    setAnchor((current) =>
      next === 'week' && current.y === today.y && current.m === today.m ? today : current,
    );
  }

  return (
    <div className="fyp2">
      <Fyp2Banner />
      <PageHeader
        title={copy.heading}
        documentTitle={`${copy.heading} — ${fyp2Copy.appName}`}
        lead={copy.lead}
      >
        <SourceBadge source="sample" label={fyp2Copy.samplePlan} />
      </PageHeader>

      <p className="fyp2-plan-note">{copy.planNote}</p>

      <div className="fyp2-calendar-layout">
        <section className="card fyp2-calendar" aria-labelledby="calendar-title">
          <div className="fyp2-cal-toolbar">
            <h2 id="calendar-title" className="card-title fyp2-cal-title" aria-live="polite">
              {title}
            </h2>
            <div className="fyp2-cal-controls">
              <div className="fyp2-segmented" role="group" aria-label={copy.viewLabel}>
                {(['month', 'week'] as const).map((v) => (
                  <button
                    key={v}
                    type="button"
                    className="fyp2-segment"
                    aria-pressed={view === v}
                    onClick={() => switchView(v)}
                  >
                    {v === 'month' ? copy.month : copy.week}
                  </button>
                ))}
              </div>
              <div className="fyp2-nav">
                <button
                  type="button"
                  className="icon-button fyp2-nav-btn"
                  onClick={() => shift(-1)}
                  aria-label={copy.previous(unit)}
                >
                  <ChevronLeft aria-hidden="true" size={20} />
                </button>
                <button
                  type="button"
                  className="btn btn--secondary btn--sm"
                  onClick={() => setAnchor(today)}
                >
                  {copy.today}
                </button>
                <button
                  type="button"
                  className="icon-button fyp2-nav-btn"
                  onClick={() => shift(1)}
                  aria-label={copy.next(unit)}
                >
                  <ChevronRight aria-hidden="true" size={20} />
                </button>
              </div>
            </div>
          </div>
          {view === 'month' ? (
            <MonthView
              anchor={anchor}
              today={today}
              reminders={reminders}
              titleId="calendar-title"
            />
          ) : (
            <WeekView days={week} today={today} reminders={reminders} />
          )}
        </section>

        <aside className="stack fyp2-side">
          <section className="card" aria-labelledby="legend-heading">
            <h2 id="legend-heading" className="card-title">
              {copy.legendHeading}
            </h2>
            <ul className="fyp2-legend">
              {examplePlan.map((entry, index) => {
                const first = reminders.find((r) => r.entryId === entry.id);
                return (
                  <li key={entry.id} className={`fyp2-tone-${first?.tone ?? index % 3}`}>
                    <span className="fyp2-chip-letter" aria-hidden="true">
                      {first?.letter}
                    </span>
                    <span>
                      <span className="fyp2-legend-name">
                        <span className="visually-hidden">{first?.letter}: </span>
                        {entry.medicine}
                      </span>
                      <span className="muted small">{entry.times.join(', ')}</span>
                    </span>
                  </li>
                );
              })}
              <li>
                <span className="fyp2-legend-today" aria-hidden="true" />
                <span className="fyp2-legend-name">{copy.todayLegend}</span>
              </li>
            </ul>
          </section>

          <section className="card" aria-labelledby="email-heading">
            <div className="fyp2-extract-head">
              <h2 id="email-heading" className="card-title fyp2-card-title">
                <Mail aria-hidden="true" size={20} />
                {copy.emailHeading}
              </h2>
              <Fyp2Badge />
            </div>
            <p className="small">{copy.emailNote}</p>
          </section>

          <section className="card" aria-labelledby="browser-heading">
            <h2 id="browser-heading" className="card-title fyp2-card-title">
              <BellRing aria-hidden="true" size={20} />
              {copy.browserHeading}
            </h2>
            <p className="small">{copy.browserNote}</p>
            <Link to="/treatment" className="btn btn--secondary btn--sm">
              {copy.treatmentLink}
            </Link>
          </section>
        </aside>
      </div>
    </div>
  );
}
