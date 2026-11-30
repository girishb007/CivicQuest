import { defineConfig, devices } from '@playwright/test';
export default defineConfig({
  testDir: './tests/e2e', timeout: 30000, retries: 0, workers: 1,
  use: { baseURL: process.env.CQ_WEB_URL || 'http://localhost:3000', trace: 'retain-on-failure' },
  projects: [
    { name: 'desktop-chrome', use: { ...devices['Desktop Chrome'], channel: 'chrome' } },
    { name: 'mobile-chrome', use: { ...devices['Pixel 7'], channel: 'chrome' } },
    // Blocking the service worker keeps API route interception deterministic;
    // offline-shell behavior has its own source-level acceptance coverage.
    { name: 'mobile-webkit', use: { ...devices['iPhone 13'], serviceWorkers: 'block' } },
  ],
});
