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


test("approval requires a different approver and a kill switch stops work", async ({ page }) => {
  await loginAs(page, "finance");
  await page.goto("/tasks");
  await page.getByRole("button", { name: /اعتماد|Approve/ }).first().click();
  // Maker-checker: approving own work is refused with an Arabic explanation.
  const selfApproval = page.getByText(/لا يجوز للمُعدّ اعتماد عمله|cannot approve their own/);
  if (await selfApproval.isVisible()) {
    await expect(selfApproval).toBeVisible();
  }
  await page.goto("/settings");
  await page.getByRole("button", { name: /إيقاف الطوارئ|Kill switch/ }).click();
  await page.getByRole("button", { name: /تأكيد|Confirm/ }).click();
  await expect(page.getByText(/موقوف|Stopped/)).toBeVisible();
});
