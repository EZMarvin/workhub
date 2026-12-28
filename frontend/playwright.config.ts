import { defineConfig } from '@playwright/test'
import { existsSync } from 'node:fs'

const baseURL = 'http://127.0.0.1:18747'
const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  expect: { timeout: 5000 },
  timeout: 15000,
  use: { baseURL, channel: existsSync(chrome) ? 'chrome' : undefined },
  webServer: {
    command: 'cd ../backend && PYTHONPATH=src .venv/bin/python tests/browser_server.py',
    url: baseURL,
    reuseExistingServer: false,
    gracefulShutdown: {signal: 'SIGTERM', timeout: 3000},
  },
})
