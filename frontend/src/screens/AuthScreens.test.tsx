import { fireEvent, screen, waitFor } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { meetsPolicy, passwordStrength } from '../api/auth';
import { strings } from '../strings';
import { SIGNED_IN, envelope, json, mockFetch } from '../test/fetchMock';
import { expectNoAxeViolations, renderApp } from '../test/render';

const t = strings.auth;
const err = (code: string) => t.errors[code] ?? code;

function fill(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

describe('password rules (SRS policy: at least 10 characters, letters and digits)', () => {
  it('scores strength and checks the policy', () => {
    expect(passwordStrength('')).toBe(0);
    expect(passwordStrength('abc')).toBe(0);
    expect(passwordStrength('abcdefgh12')).toBe(2);
    expect(passwordStrength('Abcdefgh12!xyz')).toBe(4);
    expect(meetsPolicy('abcdefghij')).toBe(false);
    expect(meetsPolicy('abcdefgh12')).toBe(true);
  });
});

describe('Register (UC-USR-01)', () => {
  it('validates name, email, policy and confirmation before calling the API', async () => {
    const calls = mockFetch({});
    renderApp('/register');
    await expectNoAxeViolations();
    fill(strings.passwordLabel, 'short');
    fill(t.confirmPasswordLabel, 'different');
    fireEvent.click(screen.getByRole('button', { name: strings.registerSubmit }));
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(t.nameRequired);
    expect(alert).toHaveTextContent(t.emailInvalid);
    expect(alert).toHaveTextContent(t.passwordWeak);
    expect(alert).toHaveTextContent(t.passwordsDiffer);
    expect(calls.some((c) => c.url.endsWith('/auth/register'))).toBe(false);
  });

  it('shows the strength meter', () => {
    mockFetch({});
    renderApp('/register');
    fill(strings.passwordLabel, 'Abcdefgh12!xyz');
    expect(screen.getByText(t.strength[4])).toBeVisible();
  });

  it('registers and explains the demo verification link (email is FYP-II)', async () => {
    const calls = mockFetch({
      'POST /auth/register': () =>
        json(201, { user_id: 'u1', account_status: 'pending_verification' }),
    });
    renderApp('/register');
    fill(strings.nameLabel, 'Amna Khan');
    fill(strings.emailLabel, 'amna@example.com');
    fill(strings.passwordLabel, 'abcdefgh12');
    fill(t.confirmPasswordLabel, 'abcdefgh12');
    fireEvent.click(screen.getByRole('button', { name: strings.registerSubmit }));
    expect(await screen.findByText(t.registered)).toBeVisible();
    const request = calls.find((c) => c.url.endsWith('/auth/register'));
    const body = JSON.parse(String(request?.init?.body)) as Record<string, unknown>;
    expect(body).toMatchObject({
      full_name: 'Amna Khan',
      email: 'amna@example.com',
      role: 'patient',
    });
  });

  it('reports a duplicate email (alternate: EMAIL_EXISTS)', async () => {
    mockFetch({ 'POST /auth/register': () => envelope(409, 'EMAIL_EXISTS') });
    renderApp('/register');
    fill(strings.nameLabel, 'Amna Khan');
    fill(strings.emailLabel, 'amna@example.com');
    fill(strings.passwordLabel, 'abcdefgh12');
    fill(t.confirmPasswordLabel, 'abcdefgh12');
    fireEvent.click(screen.getByRole('button', { name: strings.registerSubmit }));
    expect(await screen.findByRole('alert')).toHaveTextContent(err('EMAIL_EXISTS'));
  });
});

describe('Login (UC-USR-02)', () => {
  it('logs in and opens the screening page', async () => {
    let signedIn = false;
    mockFetch({
      'POST /auth/login': () => {
        signedIn = true;
        return json(200, { user_id: 'u1', role: 'patient', full_name: 'Amna Khan' });
      },
      '/users/me': () => (signedIn ? json(200, SIGNED_IN) : envelope(401, 'UNAUTHENTICATED')),
      '/screenings/models': () => json(200, []),
    });
    renderApp('/login');
    await expectNoAxeViolations();
    fill(strings.emailLabel, 'amna@example.com');
    fill(strings.passwordLabel, 'abcdefgh12');
    fireEvent.click(screen.getByRole('button', { name: strings.loginSubmit }));
    expect(
      await screen.findByRole('heading', { level: 1, name: strings.screening.heading }),
    ).toBeVisible();
    expect(screen.getByText(strings.signedInAs('Amna Khan'))).toBeInTheDocument();
  });

  it('shows wrong-password and lockout messages (alternates 2a, 2b)', async () => {
    let attempt = 0;
    mockFetch({
      'POST /auth/login': () => {
        attempt += 1;
        return attempt === 1
          ? envelope(401, 'INVALID_CREDENTIALS')
          : envelope(423, 'ACCOUNT_LOCKED', { locked_until: '2026-12-01T10:15:00Z' });
      },
    });
    renderApp('/login');
    fill(strings.emailLabel, 'amna@example.com');
    fill(strings.passwordLabel, 'wrong-password1');
    fireEvent.click(screen.getByRole('button', { name: strings.loginSubmit }));
    expect(await screen.findByRole('alert')).toHaveTextContent(err('INVALID_CREDENTIALS'));
    fireEvent.click(screen.getByRole('button', { name: strings.loginSubmit }));
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('01 Dec 2026, 15:15 (PKT)'),
    );
  });

  it('offers a new verification link when the email is not verified', async () => {
    const calls = mockFetch({
      'POST /auth/login': () => envelope(403, 'ACCOUNT_PENDING_VERIFICATION'),
      'POST /auth/verify-email/resend': () => json(202, {}),
    });
    renderApp('/login');
    fill(strings.emailLabel, 'amna@example.com');
    fill(strings.passwordLabel, 'abcdefgh12');
    fireEvent.click(screen.getByRole('button', { name: strings.loginSubmit }));
    fireEvent.click(await screen.findByRole('button', { name: t.resend }));
    expect(await screen.findByText(t.resendDone)).toBeVisible();
    expect(calls.some((c) => c.url.endsWith('/auth/verify-email/resend'))).toBe(true);
  });

  it('shows Google sign-in as not configured without a client ID', async () => {
    mockFetch({});
    renderApp('/login');
    expect(await screen.findByRole('button', { name: /Continue with Google/ })).toBeDisabled();
    expect(screen.getByText(t.googleNotConfigured, { selector: 'p' })).toBeVisible();
  });
});

describe('Password reset and verification (UC-USR-03)', () => {
  it('creates a reset link and says it is in the server console', async () => {
    mockFetch({ 'POST /auth/password-reset/request': () => json(202, {}) });
    renderApp('/forgot-password');
    fill(strings.emailLabel, 'amna@example.com');
    fireEvent.click(screen.getByRole('button', { name: t.forgotSubmit }));
    expect(await screen.findByText(t.forgotDone)).toBeVisible();
  });

  it('sets a new password from the link', async () => {
    mockFetch({
      'POST /auth/password-reset/confirm': () => new Response(null, { status: 204 }),
    });
    renderApp('/reset-password?token=abc');
    fill(strings.passwordLabel, 'abcdefgh12');
    fill(t.confirmPasswordLabel, 'abcdefgh12');
    fireEvent.click(screen.getByRole('button', { name: t.resetSubmit }));
    expect(await screen.findByText(t.resetDone)).toBeVisible();
  });

  it('reports an expired verification link', async () => {
    mockFetch({ 'POST /auth/verify-email': () => envelope(400, 'TOKEN_INVALID') });
    renderApp('/verify-email?token=old');
    expect(await screen.findByRole('alert')).toHaveTextContent(err('TOKEN_INVALID'));
  });
});
