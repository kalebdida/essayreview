import { defineConfig, devices } from "@playwright/test";
// The test browser has no graphics chip, so MARGIN shows it flat pictures (components/three/depth.ts). Tests that look at the 3D scenes choose "always" first.
// A press on something that isn't there gives up after a minute and a half; only waiting for a local model (expect with its own timeout) may take longer.
// Assumes ./start.sh (or dev servers) already running on :3000 with the backend on :8000.
export default defineConfig({
  testDir: "./e2e",
  timeout: 15 * 60_000,
  workers: 1,
  use: { baseURL: process.env.E2E_BASE_URL || "http://localhost:3000", trace: "off", actionTimeout: Number(process.env.E2E_ACTION_TIMEOUT) || 90_000, navigationTimeout: 90_000, launchOptions: process.env.PW_CHROMIUM ? { executablePath: process.env.PW_CHROMIUM } : {} },
  projects: [{ name: "desktop", use: { ...devices["Desktop Chrome"] } }, { name: "mobile", use: { ...devices["Pixel 7"] }, testMatch: /mobile|revise|example|guide|lesson|place/ }],
});
