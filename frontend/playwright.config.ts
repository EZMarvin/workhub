import { defineConfig } from '@playwright/test'
import { existsSync } from 'node:fs'
import { join } from 'node:path'

const baseURL = 'http://127.0.0.1:18747'
const windows = process.platform === 'win32'
const folders = ['PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'].map(name => process.env[name] ?? '')
const chrome = windows
  ? folders.filter(Boolean).map(folder => join(folder, 'Google', 'Chrome', 'Application', 'chrome.exe'))
  : ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  expect: { timeout: 5000 },
  timeout: 15000,
  use: { baseURL, channel: chrome.some(path => existsSync(path)) ? 'chrome' : undefined },
  webServer: {
    command: `${windows ? '.venv\\Scripts\\python.exe' : '.venv/bin/python'} tests/browser_server.py`,
    cwd: '../backend',
    env: { PYTHONPATH: 'src' },
    url: baseURL,
    reuseExistingServer: false,
    gracefulShutdown: {signal: 'SIGTERM', timeout: 3000},
  },
})
