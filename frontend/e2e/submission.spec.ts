import { expect, test, type Page } from '@playwright/test';
import { mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

/**
 * Screenshots for the FYP-I submission (docs/submission/ui_screens/). Runs only in the
 * `submission` project:
 *   npm run sync-report -- <summary.json>   (real numbers; otherwise sample data, labelled)
 *   npm run build
 *   PW_CHANNEL=chrome UI_SHOTS_DIR=<raw folder> npx playwright test --project=submission
 * The raw PNGs are then optimised by docs/submission/scripts/optimise_ui_screens.py.
 */
const outDir = resolve(
  process.env.UI_SHOTS_DIR ??
    resolve(
      dirname(fileURLToPath(import.meta.url)),
      '..',
      '..',
      'docs',
      'submission',
      'ui_screens',
    ),
);

const DESKTOP = { width: 1920, height: 1080 };
const MOBILE = { width: 390, height: 844 };

const SCREENS: [string, string][] = [
  ['01-login', '/login'],
  ['02-upload', '/upload'],
  ['03-result-oscc-suspected', '/result/case-a'],
  ['04-result-inconclusive', '/result/case-b'],
  ['05-result-non-oscc', '/result/case-c'],
  ['06-compare-models', '/compare?case=case-a'],
  ['07-hospitals', '/hospitals'],
  ['08-treatment-reminders', '/treatment'],
  ['09-admin-benchmark', '/admin'],
  ['10-chatbot-coming-soon', '/support'],
];

const MOBILE_SCREENS: [string, string][] = [
  ['m1-upload', '/upload'],
  ['m2-result-oscc-suspected', '/result/case-a'],
  ['m3-hospitals', '/hospitals'],
];

async function capture(page: Page, name: string, path: string) {
  mkdirSync(outDir, { recursive: true });
  await page.goto(path);
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expect(page.getByText(/Demo mode/).first()).toBeVisible();
  await page.waitForLoadState('networkidle');
  await page.screenshot({ path: resolve(outDir, `${name}.png`), fullPage: true });
}

test.describe('desktop 1920x1080', () => {
  test.use({ viewport: DESKTOP });
  for (const [name, path] of SCREENS) {
    test(name, async ({ page }) => capture(page, name, path));
  }
});

test.describe('mobile 390x844', () => {
  test.use({ viewport: MOBILE, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  for (const [name, path] of MOBILE_SCREENS) {
    test(name, async ({ page }) => capture(page, name, path));
  }
});

/** Extra widths for visual QA only (not committed): UI_QA_WIDTHS=1. */
if (process.env.UI_QA_WIDTHS) {
  for (const width of [1366, 768]) {
    test.describe(`qa ${width}`, () => {
      test.use({ viewport: { width, height: 900 } });
      for (const [name, path] of SCREENS) {
        test(`qa-${width}-${name}`, async ({ page }) => capture(page, `qa-${width}-${name}`, path));
      }
    });
  }
}
