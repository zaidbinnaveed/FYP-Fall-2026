import { expect, test, type Page } from '@playwright/test';
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { strings } from '../src/strings';

const outDir = process.env.UI_SHOTS_DIR ?? '';
const outbox = process.env.DEMO_OUTBOX_FILE ?? '';
const image = process.env.DEMO_IMAGE ?? '';

test.skip(
  !outDir || !outbox || !image,
  'needs UI_SHOTS_DIR, DEMO_OUTBOX_FILE, DEMO_IMAGE and the demo stack',
);

const PAGES: [string, string][] = [
  ['02-login', '/login'],
  ['03-register', '/register'],
  ['06-research-results', '/research'],
  ['08-treatment-reminders', '/treatment'],
  ['09-fyp2-hub', '/fyp2'],
  ['10-fyp2-appointments', '/fyp2/appointments'],
  ['11-fyp2-prescriptions', '/fyp2/prescriptions'],
  ['12-fyp2-reminders-calendar', '/fyp2/reminders'],
  ['13-admin-benchmark', '/admin'],
  ['14-support', '/support'],
];

function verificationLink(to: string): string {
  const lines = existsSync(outbox) ? readFileSync(outbox, 'utf8').trim().split('\n') : [];
  for (const line of lines.reverse()) {
    const entry = JSON.parse(line) as { kind: string; to: string; link: string };
    if (entry.kind === 'email verification' && entry.to === to) return entry.link;
  }
  throw new Error(`no verification link for ${to}`);
}

async function signIn(page: Page) {
  const email = `shots.${Date.now()}.${Math.round(Math.random() * 1e6)}@example.com`;
  const password = 'Histology2026x';
  const register = await page.request.post('/api/v1/auth/register', {
    data: { full_name: 'Demo Evaluator', email, password, role: 'patient', profile: {} },
  });
  expect(register.status()).toBe(201);
  const token = new URL(verificationLink(email)).searchParams.get('token');
  const verify = await page.request.post('/api/v1/auth/verify-email', { data: { token } });
  expect(verify.status()).toBe(200);
  const login = await page.request.post('/api/v1/auth/login', { data: { email, password } });
  expect(login.status()).toBe(200);
}

async function capture(page: Page, name: string) {
  mkdirSync(outDir, { recursive: true });
  await page.waitForLoadState('networkidle');
  await page.screenshot({ path: resolve(outDir, `${name}.png`), fullPage: true });
}

for (const [label, viewport, prefix] of [
  ['desktop', { width: 1920, height: 1080 }, ''],
  ['mobile', { width: 390, height: 844 }, 'm-'],
] as const) {
  test.describe(label, () => {
    test.use({ viewport, reducedMotion: 'reduce' });

    test(`${label} pages`, async ({ page, context }) => {
      test.setTimeout(300_000);
      await page.goto('/');
      await expect(page.getByRole('link', { name: /Try the model/ }).first()).toBeVisible();
      await capture(page, `${prefix}01-landing`);

      await signIn(page);
      for (const [name, path] of PAGES) {
        await page.goto(path);
        await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
        await capture(page, `${prefix}${name}`);
      }

      await page.goto('/screening');
      await expect(page.getByRole('radio', { name: /ViT-B\/16/ })).toBeChecked();
      await capture(page, `${prefix}04-screening-upload`);
      await page.getByLabel(strings.uploadFileLabel).setInputFiles(image);
      await page.getByRole('button', { name: strings.screening.submit }).click();
      await expect(page.getByTestId('result-card')).toBeVisible({ timeout: 180_000 });
      await capture(page, `${prefix}05-screening-result`);

      await page.getByRole('button', { name: strings.screening.explain }).click();
      const dialog = page.getByRole('dialog', { name: strings.assistant.title });
      await expect(dialog.locator('.assistant-msg--assistant .rich-text').last()).toBeVisible({
        timeout: 60_000,
      });
      await page.screenshot({ path: resolve(outDir, `${prefix}15-assistant.png`) });

      await context.grantPermissions(['geolocation']);
      await context.setGeolocation({ latitude: 24.860794, longitude: 67.001137 });
      await page.goto('/hospitals');
      await page.getByRole('button', { name: strings.location.useLocation }).click();
      await expect(page.getByTestId('coords')).toBeVisible();
      await capture(page, `${prefix}07-find-care`);
    });
  });
}
