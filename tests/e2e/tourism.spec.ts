// E2E spec — runs against the Next.js frontend + API in CI (compose.test.yaml).
// Authored scenarios; execution requires Playwright browsers (not in the authoring sandbox).
import { test, expect } from "@playwright/test";

const API = process.env.E2E_API_BASE || "http://localhost:8000";

async function loginAs(page, role: string) {
  await page.goto("/login");
  await page.getByLabel(/البريد|Email/).fill(process.env.E2E_USER || "tester@example.com");
  await page.getByLabel(/كلمة المرور|Password/).fill(process.env.E2E_PASSWORD || "");
  await page.getByRole("button", { name: /دخول|Sign in/ }).click();
}


test("tourism documents to monitoring report", async ({ page }) => {
  await loginAs(page, "tourism");
  await page.goto("/tourism/monitoring");
  await page.getByLabel(/ملف|File/).setInputFiles("tests/fixtures/tourism_records.csv");
  await page.getByRole("button", { name: /معاينة|Preview/ }).click();
  // Unverified official templates must be labelled as such.
  await expect(page.getByText(/يحتاج تحققاً|needs verification/)).toBeVisible();
});
