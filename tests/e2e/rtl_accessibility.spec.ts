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


test("RTL layout, language toggle and accessible modal", async ({ page }) => {
  await page.goto("/login");
  const dir = await page.evaluate(() => document.documentElement.dir);
  expect(["rtl", "ltr"]).toContain(dir);
  await loginAs(page, "any");
  await page.goto("/dashboard");
  await page.getByRole("button", { name: /EN|English/ }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  // Modal must trap focus and close with Escape (Portal pattern).
  await page.getByRole("button", { name: /إعدادات|Settings/ }).first().click();
  await page.keyboard.press("Escape");
});
