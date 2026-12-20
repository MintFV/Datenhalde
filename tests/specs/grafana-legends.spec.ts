import { test, expect, type Page } from '@playwright/test';

const EXPECTED_COLORS: Record<string, string> = {
  'uwbox01': 'rgb(142, 68, 173)',
  'uwbox22': 'rgb(55, 135, 45)',
  'de-hh-mintfv-uwbox22': 'rgb(55, 135, 45)',
  'uwbox23': 'rgb(242, 204, 12)',
  'de-hh-mintfv-uwbox23': 'rgb(242, 204, 12)',
  'de-hh-mintfv-uwbox02': 'rgb(255, 120, 10)',
};

type LegendRow = { label: string; color: string };

async function openPublicDashboard(page: Page): Promise<void> {
  const url = process.env.PW_GRAFANA_PUBLIC_URL;
  if (url) {
    await page.goto(url);
  } else {
    await page.goto('/');
    const src = await page.locator('iframe[src*="public-dashboards"]').first().getAttribute('src');
    expect(src).toBeTruthy();
    await page.goto(src!);
  }
  await expect(page.getByText('Aktuelle Werte')).toBeVisible({ timeout: 30_000 });
  await page.waitForTimeout(10_000);
}

async function readLegends(page: Page): Promise<LegendRow[]> {
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await page.waitForTimeout(4_000);
  return page.evaluate(() =>
    [...document.querySelectorAll('[data-testid^="data-testid VizLegend series "]')].map((el) => {
      const icon = el.querySelector('[data-testid="series-icon"]');
      return {
        label: el.textContent?.trim() ?? '',
        color: icon ? getComputedStyle(icon).backgroundColor : '',
      };
    })
  );
}

test.describe('Grafana legends', () => {
  test.setTimeout(90_000);

  test('series labels carry unit and no value prefix', async ({ page }) => {
    await openPublicDashboard(page);
    const rows = await readLegends(page);
    expect(rows.length).toBeGreaterThan(0);
    expect(rows.some((row) => row.label.startsWith('°C '))).toBeTruthy();
    expect(rows.some((row) => row.label.startsWith('% '))).toBeTruthy();
    expect(rows.filter((row) => row.label.startsWith('value '))).toEqual([]);
  });

  test('colors are stable per identity', async ({ page }) => {
    await openPublicDashboard(page);
    const rows = await readLegends(page);
    for (const row of rows) {
      const identity = row.label.replace(/^(°C|%) /, '');
      const expected = EXPECTED_COLORS[identity];
      if (expected) {
        expect(row.color, row.label).toBe(expected);
      }
    }
    const pairs = [
      ['°C de-hh-mintfv-uwbox22', '°C uwbox22'],
      ['°C de-hh-mintfv-uwbox23', '°C uwbox23'],
    ];
    for (const [oldLabel, newLabel] of pairs) {
      const oldRow = rows.find((row) => row.label === oldLabel);
      const newRow = rows.find((row) => row.label === newLabel);
      if (oldRow && newRow) {
        expect(oldRow.color).toBe(newRow.color);
      }
    }
  });
});
