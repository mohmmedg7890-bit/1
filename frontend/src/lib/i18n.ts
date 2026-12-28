import ar from "../locales/ar.json";
import en from "../locales/en.json";
import type { Direction, Locale } from "./types";

export const dictionaries: Record<Locale, Record<string, string>> = {
  ar: ar as Record<string, string>,
  en: en as Record<string, string>,
};

export function directionOf(locale: Locale): Direction {
  return locale === "ar" ? "rtl" : "ltr";
}

export function t(locale: Locale, key: string): string {
  return dictionaries[locale][key] || key;
}
