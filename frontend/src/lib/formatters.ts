import type { Locale } from "./types";

/** Money is handled as strings/Decimals on the server; the UI only formats. */
export function formatMoney(value: string | number, locale: Locale = "ar", currency = "SAR"): string {
  const num = typeof value === "number" ? value : Number(value);
  if (Number.isNaN(num)) return String(value);
  const tag = locale === "ar" ? "ar-SA-u-nu-latn" : "en-SA";
  return new Intl.NumberFormat(tag, {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

export function formatDate(value: string | Date, locale: Locale = "ar"): string {
  const d = typeof value === "string" ? new Date(value) : value;
  if (Number.isNaN(d.getTime())) return String(value);
  const tag = locale === "ar" ? "ar-SA" : "en-GB";
  return new Intl.DateTimeFormat(tag, { dateStyle: "medium" }).format(d);
}
