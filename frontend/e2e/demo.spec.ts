import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { strings } from '../src/strings';

const outbox = process.env.DEMO_OUTBOX_FILE ?? '';
const image = process.env.DEMO_IMAGE ?? '';
const shots = process.env.DEMO_SHOTS_DIR ?? '';

test.skip(!outbox || !image, 'needs the running demo stack: DEMO_OUTBOX_FILE and DEMO_IMAGE');

async function axe(page: Page) {
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'])
    .analyze();
  expect(
    results.violations.map(
      (v) =>
        `${v.id}: ${v.help} :: ${v.nodes.map((n) => `${n.target.join(' ')} ${n.failureSummary ?? ''}`).join(' | ')}`,
    ),
  ).toEqual([]);
}

async function shot(page: Page, name: string) {
  if (!shots) return;
  mkdirSync(shots, { recursive: true });
  await page.screenshot({ path: resolve(shots, `${name}.png`), fullPage: true });
}

function lastLink(kind: string, to: string): string {
  const lines = existsSync(outbox) ? readFileSync(outbox, 'utf8').trim().split('\n') : [];
  for (const line of lines.reverse()) {
    const entry = JSON.parse(line) as { kind: string; to: string; link: string };
    if (entry.kind === kind && entry.to === to) return entry.link;
  }
  throw new Error(`no ${kind} link for ${to}`);
}

test('landing → sign up → verify → log in → screen a real image → assistant → maps', async ({
  page,
  context,
}) => {
  test.setTimeout(240_000);
  const email = `demo.${Date.now()}@example.com`;
  const password = 'Histology2026x';

  await page.goto('/');
  await expect(page.getByRole('link', { name: /Start Image Screening/ }).first()).toBeVisible();
  await page.waitForTimeout(3000);
  await axe(page);
  await shot(page, 'landing');
  await page.goto('/register');

  await expect(
    page.getByRole('heading', { level: 1, name: strings.registerHeading }),
  ).toBeVisible();
  await page.getByLabel(strings.nameLabel).fill('Demo Evaluator');
  await page.getByLabel(strings.emailLabel).fill(email);
  await page.getByLabel(strings.passwordLabel, { exact: true }).fill(password);
  await page.getByLabel(strings.auth.confirmPasswordLabel).fill(password);
  await axe(page);
  await page.getByRole('button', { name: strings.registerSubmit }).click();
  await expect(page.getByText(strings.auth.registered)).toBeVisible();

  const link = new URL(lastLink('email verification', email));
  await page.goto(`${link.pathname}${link.search}`);
  await expect(page.getByText(strings.auth.verifyDone)).toBeVisible();
  await page.getByRole('link', { name: strings.nav.login }).last().click();

  await page.getByLabel(strings.emailLabel).fill(email);
  await page.getByLabel(strings.passwordLabel, { exact: true }).fill(password);
  await page.getByRole('button', { name: strings.loginSubmit }).click();

  await expect(
    page.getByRole('heading', { level: 1, name: strings.screening.heading }),
  ).toBeVisible();
  await expect(
    page
      .getByRole('region', { name: strings.screening.modelHeading })
      .getByText('ViT-B/16', { exact: true }),
  ).toBeVisible();
  await axe(page);
  await shot(page, 'screening-upload');
  await page.getByLabel(strings.uploadFileLabel).setInputFiles(image);
  const started = Date.now();
  await page.getByRole('button', { name: strings.screening.submit }).click();
  const card = page.getByTestId('result-card');
  await expect(card).toBeVisible({ timeout: 180_000 });
  const wallMs = Date.now() - started;
  const outcome = await page.getByTestId('outcome-text').innerText();
  const inferenceTime = await page.getByTestId('inference-time').innerText();
  const tau = await page
    .getByText(strings.thresholdLabel)
    .locator('xpath=following-sibling::dd')
    .innerText();
  const p = await page
    .getByText(strings.probabilityLabel)
    .locator('xpath=following-sibling::dd')
    .innerText();
  await expect(
    page.getByRole('img', { name: new RegExp(strings.screening.explanationHeading) }),
  ).toBeVisible();
  await expect(page.getByTestId('disclaimer').first()).toBeVisible();
  await axe(page);
  await shot(page, 'screening-result');

  await page.getByRole('button', { name: strings.screening.explain }).click();
  const dialog = page.getByRole('dialog', { name: strings.assistant.title });
  await expect(dialog).toBeVisible();
  await dialog.getByRole('checkbox', { name: /Share model/ }).check();
  await dialog.getByRole('button', { name: strings.assistant.explainResult }).click();
  await expect(dialog.locator('.assistant-msg--assistant').last()).not.toHaveText(
    strings.assistant.thinking,
    {
      timeout: 60_000,
    },
  );
  await expect(dialog.locator('.assistant-msg--assistant .rich-text').last()).toBeVisible({
    timeout: 60_000,
  });
  const reply = await dialog.locator('.assistant-msg--assistant .rich-text').last().innerText();
  await axe(page);
  await shot(page, 'assistant-explanation');

  await context.grantPermissions(['geolocation']);
  await context.setGeolocation({ latitude: 24.860794, longitude: 67.001137 });
  await page.goto('/hospitals');
  await page.getByRole('button', { name: strings.location.useLocation }).click();
  await expect(page.getByTestId('coords')).toHaveText(strings.location.coords('24.86', '67.00'));
  await expect(
    page.getByRole('link', { name: new RegExp(strings.location.openMaps) }),
  ).toHaveAttribute(
    'href',
    'https://www.google.com/maps/search/?api=1&query=oncology+hospital+near+24.86,67.00',
  );
  await axe(page);
  await shot(page, 'find-care');
  await page.getByRole('button', { name: strings.logOut }).click();
  await expect(page.getByRole('link', { name: strings.nav.login })).toBeVisible();
  await page.goto('/admin');
  await expect(page).toHaveURL(/\/login$/);

  if (shots) {
    writeFileSync(
      resolve(shots, 'demo-run.json'),
      JSON.stringify(
        { image, p, tau, outcome, inferenceTime, wallMs, assistantReply: reply },
        null,
        2,
      ),
    );
  }
});
