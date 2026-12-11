import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  reporter: [["list"]],
  outputDir: "test-results",
  use: { baseURL: "http://localhost:4173", ...devices["Desktop Chrome"], deviceScaleFactor: 1 },
  webServer: { command: "npm run preview", url: "http://localhost:4173", reuseExistingServer: false, timeout: 60_000 },
});
