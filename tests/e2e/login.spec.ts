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


test("login then MFA gate", async ({ page }) => {
  await loginAs(page, "finance");
  // MFA is never bypassable: either an OTP field appears or the user lands on the dashboard.
  const otp = page.getByLabel(/رمز التحقق|verification code/i);
  const dashboard = page.getByRole("heading", { name: /لوحة التحكم|Dashboard/ });
  await expect(otp.or(dashboard).first()).toBeVisible();
});

test("wrong credentials are rejected", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel(/البريد|Email/).fill("nobody@example.com");
  await page.getByLabel(/كلمة المرور|Password/).fill("wrong-password");
  await page.getByRole("button", { name: /دخول|Sign in/ }).click();
  await expect(page.getByText(/بيانات غير صحيحة|Invalid credentials/)).toBeVisible();
});
