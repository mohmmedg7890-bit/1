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


test("VAT draft preparation and human approval snapshot", async ({ page }) => {
  await loginAs(page, "finance");
  await page.goto("/tax/returns");
  await page.getByRole("button", { name: /تحضير مسودة|Prepare draft/ }).click();
  await expect(page.getByText(/مسودة|Draft/)).toBeVisible();
  await page.getByRole("button", { name: /اعتماد|Approve/ }).click();
  await expect(page.getByText(/بانتظار الاعتماد|Awaiting approval|معتمد|Approved/)).toBeVisible();
  // No receipt reference = never "filed".
  await expect(page.getByText(/لم يُقدَّم|Not filed/)).toBeVisible();
});
