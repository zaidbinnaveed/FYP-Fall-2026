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
  '/support',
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
  await expect(page.getByRole('link', { name: /Try the model/ }).first()).toHaveAttribute(
    'href',
    '/screening',
  );
  await expect(page.getByRole('link', { name: /Sign up/ }).first()).toHaveAttribute(
    'href',
    '/register',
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
  await expect(dialog.getByText(strings.assistant.imagesNever, { exact: false })).toBeVisible();
  await expectNoAxeViolations(page);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: strings.assistant.open })).toBeVisible();
});

test('screening asks visitors to log in', async ({ page }) => {
  await page.goto('/screening');
  await expect(page.getByText(strings.screening.loginNeeded)).toBeVisible();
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
