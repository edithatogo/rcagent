import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './test/browser', testMatch: '**/*.spec.mjs',
  fullyParallel: true, forbidOnly: true, retries: 0,
  workers: 2, timeout: 60_000,
  reporter: [['list'], ['html', { open: 'never' }], ['json', { outputFile: 'artifacts/browser-results.json' }]],
  outputDir: 'test-results',
  use: { baseURL: 'http://127.0.0.1:4178', headless: true, trace: 'retain-on-failure', screenshot: 'only-on-failure' },
  projects: [
    { name: 'chromium-wide', use: { browserName: 'chromium', viewport: { width: 1440, height: 1000 } } },
    { name: 'chromium-narrow', use: { browserName: 'chromium', viewport: { width: 320, height: 900 } } },
    { name: 'chromium-css-zoom-200', metadata: { presentationScale: 2, scaleMechanism: 'CSS zoom; not native browser zoom' }, use: { browserName: 'chromium', viewport: { width: 1280, height: 1000 } } },
  ],
  webServer: { command: 'npm run build && node scripts/browser-server.mjs', url: 'http://127.0.0.1:4178/health', reuseExistingServer: false, timeout: 120_000 },
});
