import { test, expect } from '@playwright/test';

// Selfservice has rate limiting (5r/s, burst 30 + global 10r/s, burst 30).
// Tests are consolidated to minimize page loads.

test.describe('Selfservice Portal', () => {

  test('health endpoint returns ok JSON', async ({ request }) => {
    const res = await request.get('/selfservice/health');
    expect(res.ok()).toBeTruthy();
    const body = await res.json();
    expect(body.status).toBe('ok');
  });

  test('root redirects to login for unauthenticated users', async ({ page }) => {
    await page.goto('/selfservice/');
    await expect(page).toHaveURL(/anmelden|dashboard/);
  });

  // NOTE: /selfservice/dashboard redirect uses ?next=%2Fselfservice%2Fdashboard
  // which is blocked by nginx's is_malformed_uri rule (%2f detection).
  // Known Flask/nginx conflict – tested via API.
  test('dashboard requires authentication (API)', async ({ request }) => {
    const res = await request.fetch('/selfservice/dashboard', {
      maxRedirects: 0,
    });
    expect(res.status()).toBe(302);
    const location = res.headers()['location'] || '';
    expect(location).toContain('anmelden');
  });

  test('login page: form, branding, links, bootstrap', async ({ page }) => {
    await page.goto('/selfservice/anmelden');

    await expect(page).toHaveTitle(/Anmelden/);
    await expect(page.locator('.navbar-brand')).toContainText('MintFV Selfservice');
    await expect(page.locator('input[name="email"]')).toBeVisible();
    await expect(page.locator('input[name="password"]')).toBeVisible();
    await expect(page.locator('input[type="submit"]')).toBeVisible();
    await expect(page.locator('a[href*="registrieren"]')).toBeVisible();
    await expect(page.locator('a[href*="passwort-vergessen"]')).toBeVisible();

    // Bootstrap & responsive
    const bootstrapLink = page.locator('link[href*="bootstrap"]');
    await expect(bootstrapLink.first()).toHaveAttribute('href', /bootstrap/);
    const viewport = page.locator('meta[name="viewport"]');
    await expect(viewport).toHaveAttribute('content', /width=device-width/);
  });

  // Consolidate all other page checks into a single browser session
  // to stay within rate limits (reuses same page/context).
  test('all auth pages load correctly', async ({ page }) => {
    // Registration
    await page.goto('/selfservice/registrieren');
    await expect(page).toHaveTitle(/Registrieren/);
    await expect(page.locator('input[name="email"]')).toBeVisible();
    await expect(page.locator('input[name="display_name"]')).toBeVisible();
    await expect(page.locator('input[name="password"]')).toBeVisible();
    await expect(page.locator('input[name="password_confirm"]')).toBeVisible();
    await expect(page.locator('a[href="/selfservice/anmelden"]')).toBeVisible();

    // Forgot Password (navigate from same context, reuses connection)
    await page.goto('/selfservice/passwort-vergessen');
    await expect(page).toHaveTitle(/Passwort vergessen/);
    await expect(page.locator('input[name="email"]')).toBeVisible();
    await expect(page.locator('a[href*="anmelden"]')).toBeVisible();

    // Resend Verification
    await page.goto('/selfservice/verifizierung-erneut-senden');
    await expect(page).toHaveTitle(/Bestätigung erneut senden/);
    await expect(page.locator('input[name="email"]')).toBeVisible();
  });

  test('shows error on invalid login', async ({ page }) => {
    await page.goto('/selfservice/anmelden');
    await page.fill('input[name="email"]', 'nonexistent@example.com');
    await page.fill('input[name="password"]', 'wrongpassword');
    await page.click('input[type="submit"]');
    await expect(page.locator('.alert-danger, .flash-container .alert')).toBeVisible();
  });

  test('password is masked by default and can be revealed', async ({ page, baseURL }) => {
    await page.setContent(`
      <html><body>
        <code id="mqtt-password" class="text-muted" data-value="geheim" data-visible="false">••••••••</code>
        <button type="button" id="password-toggle"><i class="bi bi-eye"></i></button>
      </body></html>
    `);
    await page.addScriptTag({ url: `${baseURL}/selfservice/static/js/credentials.js` });

    await expect(page.locator('#mqtt-password')).toHaveText('••••••••');
    await expect(page.locator('#mqtt-password')).toHaveClass(/text-muted/);

    await page.click('#password-toggle');
    await expect(page.locator('#mqtt-password')).toHaveText('geheim');
    await expect(page.locator('#mqtt-password')).not.toHaveClass(/text-muted/);

    await page.click('#password-toggle');
    await expect(page.locator('#mqtt-password')).toHaveText('••••••••');
  });

  test('Tasmota config download and QR use the same backlog', async ({ page, baseURL }) => {
    const backlog = 'Backlog0 MqttHost example.test; MqttPort 8883; MqttUser sensor; '
      + 'MqttPassword geheim; MqttClient esp01; Topic umweltbox/de-hh-gs-test/esp01; '
      + 'FullTopic umweltbox/%topic%/%prefix%/; SetOption3 1; TelePeriod 300';
    await page.setContent(`
      <html><body>
        <code id="tasmota-backlog">${backlog}</code>
        <button type="button" id="tasmota-download">Download</button>
        <div id="tasmota-qr"></div>
      </body></html>
    `);
    await page.addScriptTag({ url: `${baseURL}/selfservice/static/js/qrcode.min.js` });
    await page.addScriptTag({ url: `${baseURL}/selfservice/static/js/tasmota-config.js` });

    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.click('#tasmota-download'),
    ]);
    expect(download.suggestedFilename()).toBe('tasmota_config.txt');
    const stream = await download.createReadStream();
    let content = '';
    for await (const chunk of stream) {
      content += chunk.toString();
    }
    expect(content.trim()).toBe(backlog);

    const qrSrc = await page.locator('#tasmota-qr img').getAttribute('src');
    const expectedSrc = await page.evaluate((text) => {
      const factory = (window as unknown as {
        qrcode: (type: number, level: string) => {
          addData(value: string): void;
          make(): void;
          createImgTag(cell: number, margin: number): string;
        };
      }).qrcode;
      const qr = factory(0, 'M');
      qr.addData(text);
      qr.make();
      const holder = document.createElement('div');
      holder.innerHTML = qr.createImgTag(4, 8);
      return holder.querySelector('img')?.getAttribute('src');
    }, content.trim());
    expect(qrSrc).toBe(expectedSrc);
    expect(qrSrc).toContain('data:image');
  });
});
