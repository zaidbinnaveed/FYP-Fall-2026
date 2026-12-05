import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import { strings } from '../src/strings';

async function expectNoAxeViolations(page: Page) {
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'])
    .analyze();
  const summary = results.violations.map(
    (v) => `${v.id}: ${v.help} (${v.nodes.map((n) => n.target.join(' ')).join('; ')})`,
  );
  expect(summary).toEqual([]);
}

const APP_PAGES = [
  '/login',
  '/register',
  '/forgot-password',
  '/screening',
  '/research',
  '/hospitals',
  '/treatment',
  '/contact',
  '/privacy',
  '/terms',
  '/care/recommendations',
  '/admin',
  '/fyp2',
  '/fyp2/appointments',
  '/fyp2/prescriptions',
  '/fyp2/reminders',
  '/no-such-page',
];

test.use({ reducedMotion: 'reduce' });

test('landing page: CTAs, research section and axe', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('link', { name: /Start Image Screening/ }).first()).toHaveAttribute(
    'href',
    '/screening',
  );
  await expect(page.getByRole('link', { name: /Explore Research/ }).first()).toHaveAttribute(
    'href',
    '/research',
  );
  await expectNoAxeViolations(page);
});

for (const path of APP_PAGES) {
  test(`axe and demo banner on ${path}`, async ({ page }) => {
    await page.goto(path);
    await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
    await expect(page.getByText(strings.demoBanner)).toBeVisible();
    await expectNoAxeViolations(page);
  });
}

test('keyboard: skip link moves focus to the main content', async ({ page }) => {
  await page.goto('/research');
  await page.keyboard.press('Tab');
  const skip = page.getByRole('link', { name: strings.skipToContent });
  await expect(skip).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('main#main')).toBeFocused();
});

test('assistant panel opens on any page and passes axe', async ({ page }) => {
  await page.goto('/research');
  await page.getByRole('button', { name: strings.assistant.open }).click();
  const dialog = page.getByRole('dialog', { name: strings.assistant.title });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByText(/Educational support only/)).toBeVisible();
  await expectNoAxeViolations(page);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: strings.assistant.open })).toBeVisible();
});

test('home and model link both ways and share the assistant panel', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: strings.assistant.open }).click();
  const panel = page.getByRole('dialog', { name: strings.assistant.title });
  await expect(panel).toBeVisible();
  await expect(panel.getByText(/How may I help you/)).toBeVisible();
  await panel.getByRole('button', { name: 'Open screening' }).click();
  await expect(page).toHaveURL(/\/screening$/);
  await expect(panel.getByText('Opened Screening model.')).toBeVisible();
  await panel
    .getByRole('textbox', { name: strings.assistant.inputLabel })
    .fill('Please take me to the landing page.');
  await panel.getByRole('button', { name: strings.assistant.send }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(panel.getByText('Opened Home.')).toBeVisible();
  await panel.getByRole('button', { name: strings.assistant.close }).click();

  await page.locator('#top').getByRole('link', { name: 'Start Image Screening' }).click();
  await expect(page).toHaveURL(/\/screening$/);
  await expect(page.getByRole('heading', { name: strings.screening.heading })).toBeVisible();
  await page.getByRole('button', { name: 'Aster', exact: true }).click();
  await expect(panel).toBeVisible();
  await page.getByRole('button', { name: 'Switch to dark theme' }).click();
  await expectNoAxeViolations(page);
  await panel.getByRole('button', { name: strings.assistant.close }).click();

  await page.getByRole('link', { name: 'OSCC Health Intelligence home' }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('button', { name: strings.assistant.open })).toBeVisible();
});

test('screening asks visitors to log in', async ({ page }) => {
  await page.goto('/screening');
  await expect(page.getByText(strings.screening.loginNeeded)).toBeVisible({ timeout: 15_000 });
});

test.describe('mobile 390x844', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });

  for (const path of ['/', '/screening', '/research', '/hospitals', '/fyp2/prescriptions']) {
    test(`axe on ${path}`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible();
      await expectNoAxeViolations(page);
    });
  }

  test('compact menu opens and passes axe', async ({ page }) => {
    await page.goto('/research');
    await expect(page.getByRole('navigation', { name: strings.primaryNavLabel })).toBeHidden();
    await page.getByRole('button', { name: strings.menuOpen }).click();
    await expect(page.getByRole('navigation', { name: strings.primaryNavLabel })).toBeVisible();
    await expectNoAxeViolations(page);
  });
});
