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


test("browser agent is diagnostics-only by default", async ({ page }) => {
  await loginAs(page, "operator");
  await page.goto("/browser");
  await expect(page.getByText(/تشخيص فقط|Diagnostics only/)).toBeVisible();
  const submit = page.getByRole("button", { name: /تنفيذ|Execute/ });
  await expect(submit).toBeDisabled();
});
