import { fireEvent, screen, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { demoHospitals } from '../fixtures/hospitals';
import { examplePlan } from '../fixtures/treatment';
import { defined, expectNoAxeViolations } from '../test/render';
import { AppointmentsPage } from './AppointmentsPage';
import { fyp2Copy } from './copy';
import { Fyp2Hub } from './Fyp2Hub';
import { RemindersCalendarPage } from './RemindersCalendarPage';
import { renderPage } from './renderPage';

const TODAY = { y: 2026, m: 12, d: 1 };

describe('FYP-II hub', () => {
  it('lists the three previews with the FYP-II badge and links', async () => {
    renderPage(<Fyp2Hub />);
    expect(screen.getByRole('heading', { level: 1, name: fyp2Copy.hub.heading })).toBeVisible();
    expect(screen.getAllByTestId('fyp2-badge').length).toBeGreaterThanOrEqual(4);
    expect(screen.getByRole('link', { name: 'Appointments' })).toHaveAttribute(
      'href',
      '/fyp2/appointments',
    );
    expect(screen.getByRole('link', { name: 'Prescriptions' })).toHaveAttribute(
      'href',
      '/fyp2/prescriptions',
    );
    expect(screen.getByRole('link', { name: 'Reminders calendar' })).toHaveAttribute(
      'href',
      '/fyp2/reminders',
    );
    await expectNoAxeViolations();
  });
});

describe('Appointments preview', () => {
  it('shows the badge, the sample marker and only fictional demo facilities', async () => {
    renderPage(<AppointmentsPage />);
    expect(screen.getByTestId('fyp2-badge')).toHaveTextContent('Coming in FYP-II');
    expect(document.querySelector('[data-source="sample"]')).toBeInTheDocument();
    const select = screen.getByLabelText(fyp2Copy.appointments.facilityLabel);
    const options = within(select).getAllByRole('option');
    expect(options).toHaveLength(demoHospitals.length + 1);
    for (const h of demoHospitals) expect(h.name).toMatch(/^Demo Hospital [A-E]$/);
    expect(screen.getByText(fyp2Copy.appointments.disabledNote)).toBeVisible();
    await expectNoAxeViolations();
  });

  it('disables every booking control and explains why', () => {
    renderPage(<AppointmentsPage />);
    const note = defined(screen.getByText(fyp2Copy.appointments.disabledNote).closest('[id]'));
    const facility = screen.getByLabelText(fyp2Copy.appointments.facilityLabel);
    const date = screen.getByLabelText(fyp2Copy.appointments.dateLabel);
    const book = screen.getByRole('button', { name: fyp2Copy.appointments.book });
    for (const control of [facility, date, book]) {
      expect(control).toBeDisabled();
      expect(control).toHaveAttribute('aria-disabled', 'true');
      expect(control.getAttribute('aria-describedby')).toContain(note.id);
    }
    const slots = screen.getAllByRole('button', { name: /^\d{2}:\d{2}$/ });
    expect(slots.length).toBeGreaterThan(0);
    for (const slot of slots) {
      expect(slot).toBeDisabled();
      expect(slot).toHaveAttribute('aria-disabled', 'true');
    }
  });
});

describe('Reminders calendar preview', () => {
  it('shows the example plan with the sample marker, today and the email badge', async () => {
    renderPage(<RemindersCalendarPage today={TODAY} />);
    expect(screen.getAllByTestId('fyp2-badge').length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(fyp2Copy.samplePlan)).toBeVisible();
    expect(screen.getByRole('heading', { name: 'December 2026' })).toBeVisible();
    const today = defined(document.querySelector('[aria-current="date"]'));
    expect(today).toHaveAttribute('data-date', '2026-12-01');
    for (const entry of examplePlan) {
      for (const time of entry.times) {
        expect(within(today as HTMLElement).getByText(time)).toBeInTheDocument();
      }
      expect(within(today as HTMLElement).getAllByText(entry.medicine)).toHaveLength(
        entry.times.length,
      );
    }
    expect(screen.getByRole('heading', { name: /Email reminders/ })).toBeVisible();
    expect(screen.getByRole('link', { name: fyp2Copy.reminders.treatmentLink })).toHaveAttribute(
      'href',
      '/treatment',
    );
    await expectNoAxeViolations();
  });

  it('switches to the week view and moves between periods', async () => {
    renderPage(<RemindersCalendarPage today={TODAY} />);
    fireEvent.click(screen.getByRole('button', { name: fyp2Copy.reminders.week }));
    expect(screen.getByRole('button', { name: fyp2Copy.reminders.week })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    expect(screen.getByRole('heading', { level: 2, name: '30 Nov – 6 Dec 2026' })).toBeVisible();
    expect(screen.getAllByText('Example medicine A').length).toBeGreaterThanOrEqual(7);
    fireEvent.click(screen.getByRole('button', { name: 'Next week' }));
    expect(screen.getByRole('heading', { level: 2, name: '7 Dec – 13 Dec 2026' })).toBeVisible();
    expect(document.querySelector('[aria-current="date"]')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: fyp2Copy.reminders.today }));
    expect(document.querySelector('[aria-current="date"]')).not.toBeNull();
    await expectNoAxeViolations();
  });
});
