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


test("reservation lifecycle booking to checkout", async ({ page }) => {
  await loginAs(page, "hotel");
  await page.goto("/hotels/reservations");
  await page.getByLabel(/النزيل|Guest/).fill("نزيل اختبار");
  await page.getByRole("button", { name: /حجز|Reserve/ }).click();
  await expect(page.getByText(/مؤكد|Confirmed/)).toBeVisible();
  await page.getByRole("button", { name: /تسجيل الدخول|Check-in/ }).first().click();
  await page.getByRole("button", { name: /تسجيل الخروج|Check-out/ }).first().click();
  await expect(page.getByText(/تم الخروج|Checked out/)).toBeVisible();
});

test("overlapping booking is rejected with reason", async ({ page }) => {
  await loginAs(page, "hotel");
  await page.goto("/hotels/reservations");
  await page.getByLabel(/النزيل|Guest/).fill("نزيل متداخل");
  await page.getByRole("button", { name: /حجز|Reserve/ }).click();
  await expect(page.getByText(/محجوزة مسبقاً|already booked/)).toBeVisible();
});
