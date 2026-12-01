import type { PlanEntry } from '../api/types';

export interface DayKey {
  y: number;
  m: number;
  d: number;
}

export interface CalendarDay extends DayKey {
  inMonth: boolean;
}

export interface DailyReminder {
  key: string;
  time: string;
  entryId: string;
  medicine: string;
  doseAsEntered: string;
  letter: string;
  tone: number;
}

const DISPLAY_ZONE = 'Asia/Karachi';

function toUtc(day: DayKey): Date {
  return new Date(Date.UTC(day.y, day.m - 1, day.d));
}

function fromUtc(date: Date): DayKey {
  return { y: date.getUTCFullYear(), m: date.getUTCMonth() + 1, d: date.getUTCDate() };
}

export function todayInPkt(now: Date = new Date()): DayKey {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: DISPLAY_ZONE,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(now);
  const get = (type: string) => Number(parts.find((p) => p.type === type)?.value);
  return { y: get('year'), m: get('month'), d: get('day') };
}

export function sameDay(a: DayKey, b: DayKey): boolean {
  return a.y === b.y && a.m === b.m && a.d === b.d;
}

export function dayId(day: DayKey): string {
  return `${day.y}-${String(day.m).padStart(2, '0')}-${String(day.d).padStart(2, '0')}`;
}

export function addDays(day: DayKey, days: number): DayKey {
  const date = toUtc(day);
  date.setUTCDate(date.getUTCDate() + days);
  return fromUtc(date);
}

export function addMonths(day: DayKey, months: number): DayKey {
  const index = day.y * 12 + (day.m - 1) + months;
  return { y: Math.floor(index / 12), m: (index % 12) + 1, d: 1 };
}

function mondayIndex(day: DayKey): number {
  return (toUtc(day).getUTCDay() + 6) % 7;
}

export function weekOf(day: DayKey): DayKey[] {
  const start = addDays(day, -mondayIndex(day));
  return Array.from({ length: 7 }, (_, i) => addDays(start, i));
}

export function monthGrid(year: number, month: number): CalendarDay[][] {
  const first = { y: year, m: month, d: 1 };
  const start = addDays(first, -mondayIndex(first));
  const weeks: CalendarDay[][] = [];
  let cursor = start;
  do {
    const week = Array.from({ length: 7 }, (_, i) => {
      const day = addDays(cursor, i);
      return { ...day, inMonth: day.m === month && day.y === year };
    });
    weeks.push(week);
    cursor = addDays(cursor, 7);
  } while (cursor.m === month && cursor.y === year);
  return weeks;
}

const format = (options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat('en-GB', { ...options, timeZone: 'UTC' });

export const formatMonthTitle = (day: DayKey) =>
  format({ month: 'long', year: 'numeric' }).format(toUtc(day));
export const formatLongDate = (day: DayKey) =>
  format({ weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(toUtc(day));
export const formatWeekday = (day: DayKey) => format({ weekday: 'short' }).format(toUtc(day));
export const formatShortDate = (day: DayKey) =>
  format({ day: 'numeric', month: 'short' }).format(toUtc(day));

export function formatWeekTitle(days: DayKey[]): string {
  const first = days.at(0);
  const last = days.at(-1);
  if (!first || !last) return '';
  return `${formatShortDate(first)} – ${formatShortDate(last)} ${last.y}`;
}

export function weekdayHeaders(): { short: string; long: string }[] {
  return weekOf({ y: 2026, m: 1, d: 5 }).map((day) => ({
    short: format({ weekday: 'short' }).format(toUtc(day)),
    long: format({ weekday: 'long' }).format(toUtc(day)),
  }));
}

export function dailyReminders(plan: PlanEntry[]): DailyReminder[] {
  return plan
    .flatMap((entry, index) =>
      entry.times.map((time) => ({
        key: `${entry.id}-${time}`,
        time,
        entryId: entry.id,
        medicine: entry.medicine,
        doseAsEntered: entry.doseAsEntered,
        letter: String.fromCharCode(65 + index),
        tone: index % 3,
      })),
    )
    .sort((a, b) => a.time.localeCompare(b.time));
}
