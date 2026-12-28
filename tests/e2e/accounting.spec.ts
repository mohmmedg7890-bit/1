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


test("import journal then post balanced entry", async ({ page }) => {
  await loginAs(page, "accountant");
  await expect(page.getByRole("heading", { name: /لوحة التحكم|Dashboard/ })).toBeVisible();
  await page.goto("/accounting/journals");
  await page.getByRole("button", { name: /استيراد|Import/ }).click();
  await page.getByLabel(/ملف|File/).setInputFiles("tests/fixtures/ledger.csv");
  await page.getByRole("button", { name: /معاينة|Preview/ }).click();
  await expect(page.getByText(/متوازن|Balanced/)).toBeVisible();
  await page.getByRole("button", { name: /ترحيل|Post/ }).click();
  await expect(page.getByText(/تم الترحيل|Posted/)).toBeVisible();
});
