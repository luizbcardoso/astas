import { defineConfig, devices } from "@playwright/test";

/** E10 screenshots on the real published data (the local API on :8000 through the preview proxy); not in CI. */
export default defineConfig({
  testDir: ".",
  testMatch: "screens.spec.ts",
  reporter: [["list"]],
  fullyParallel: true,
  workers: 4,
  outputDir: "../test-results/real-output",
  use: { baseURL: "http://localhost:4173", ...devices["Desktop Chrome"], deviceScaleFactor: 1 },
  webServer: { command: "npm run preview", url: "http://localhost:4173", reuseExistingServer: false, timeout: 60_000 },
});
