import { expect, test } from '@playwright/test';
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { strings } from '../src/strings';

const captureDir = process.env.OSCC_PRODUCT_SCREENSHOTS;
const googleOrigin = process.env.OSCC_GOOGLE_TEST_ORIGIN;

test('public links, My Care destinations and contact fallback', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expect(page.getByRole('heading', { name: /Who built/ })).toHaveCount(0);
  for (const path of ['/research', '/hospitals', '/fyp2', '/contact', '/privacy', '/terms']) {
    await page.goto(path);
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await expect(page.getByRole('contentinfo')).toBeVisible();
  }
  await page.goto('/fyp2');
  const main = page.getByRole('main');
  const plannedLinks = await main
    .locator('ul a')
    .evaluateAll((links) => links.map((link) => link.getAttribute('href')));
  expect(plannedLinks).toHaveLength(5);
  for (const href of plannedLinks) {
    expect(href).toBeTruthy();
    await page.goto(href ?? '/');
    await expect(main.getByText('Coming Soon', { exact: true })).toBeVisible();
    await expect(main.getByRole('heading', { name: 'Planned capabilities' })).toBeVisible();
  }
  await page.goto('/contact');
  await expect(page.getByRole('link', { name: 'zaidbinnaveed04@gmail.com' })).toHaveAttribute(
    'href',
    'mailto:zaidbinnaveed04@gmail.com',
  );
  await page.goto('/admin');
  await expect(page).toHaveURL(/\/login$/);
});

test('capture responsive product pages', async ({ page }) => {
  test.skip(!captureDir, 'Set OSCC_PRODUCT_SCREENSHOTS to save rendered evidence');
  if (!captureDir) return;
  test.setTimeout(90_000);
  mkdirSync(captureDir, { recursive: true });
  for (const [name, path] of [
    ['desktop-home', '/'],
    ['auth', '/register'],
    ['research', '/research'],
    ['find-care', '/hospitals'],
    ['coming-soon', '/fyp2/reminders'],
    ['contact', '/contact'],
    ['admin-guest', '/admin'],
  ]) {
    await page.goto(path);
    if (path === '/admin') await expect(page).toHaveURL(/\/login$/);
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await page.screenshot({ path: resolve(captureDir, `${name}.png`), animations: 'disabled' });
  }
  for (const [name, width, height] of [
    ['laptop', 1024, 768],
    ['tablet', 768, 1024],
  ] as const) {
    await page.setViewportSize({ width, height });
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    expect(await page.locator('html').evaluate((root) => root.scrollWidth)).toBeLessThanOrEqual(
      width,
    );
    await page.screenshot({ path: resolve(captureDir, `${name}-home.png`) });
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await page.screenshot({ path: resolve(captureDir, 'mobile-home.png'), animations: 'disabled' });
  await page.getByRole('button', { name: strings.assistant.open }).click();
  await expect(page.getByRole('dialog', { name: 'Aster' })).toBeVisible();
  await page.screenshot({ path: resolve(captureDir, 'mobile-aster.png'), animations: 'disabled' });
});

test('Google button initiates the real identity service', async ({ page }) => {
  test.skip(!googleOrigin, 'Set OSCC_GOOGLE_TEST_ORIGIN to an authorized origin');
  await page.goto(`${googleOrigin}/register`);
  await page.getByRole('button', { name: 'Use full-page Google sign-in' }).click();
  const button = page.getByRole('button', { name: /Continue with Google/ });
  await expect(button).toBeVisible({ timeout: 15_000 });
  if (captureDir) await page.screenshot({ path: resolve(captureDir, 'google-button.png') });
  const handoff = page.context().waitForEvent('request', {
    predicate: (request) =>
      request.isNavigationRequest() &&
      new URL(request.url()).hostname === 'accounts.google.com' &&
      !request.url().includes('/gsi/button'),
    timeout: 20_000,
  });
  await button.click();
  expect(new URL((await handoff).url()).hostname).toBe('accounts.google.com');
  await page.waitForURL((url) => url.hostname === 'accounts.google.com', { timeout: 15000 });
  await page.waitForLoadState('domcontentloaded');
  if (captureDir) {
    mkdirSync(captureDir, { recursive: true });
    await page.screenshot({ path: resolve(captureDir, 'google-handoff.png') });
  }
});

test('Google popup reaches the account sign-in page', async ({ page }) => {
  test.skip(!googleOrigin, 'Set OSCC_GOOGLE_TEST_ORIGIN to an authorized origin');
  await page.goto(`${googleOrigin}/register`);
  const button = page.getByRole('button', { name: /Continue with Google/ });
  await expect(button).toBeVisible({ timeout: 15_000 });
  const popupPromise = page.waitForEvent('popup');
  await button.click();
  const popup = await popupPromise;
  await popup.waitForURL((url) => url.hostname === 'accounts.google.com', {
    waitUntil: 'domcontentloaded',
    timeout: 15_000,
  });
  await expect(popup.locator('body')).toContainText(
    /Choose an account|Use your Google Account|Sign in/i,
  );
  await expect(popup.locator('body')).not.toContainText(/access blocked|redirect_uri_mismatch/i);
  if (captureDir) await popup.screenshot({ path: resolve(captureDir, 'google-popup.png') });
});
