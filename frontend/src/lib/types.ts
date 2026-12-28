export type Locale = "ar" | "en";
export type Direction = "rtl" | "ltr";

export interface TenantSummary {
  id: string;
  name: string;
  locale: Locale;
}

export interface SessionUser {
  id: string;
  email: string;
  roles: string[];
  tenantId: string;
}

export interface MoneyTotals {
  net: string;
  vat: string;
  total: string;
}

export interface EvidenceRef {
  kind: string;
  ref: string;
  detail?: string;
}

export type StatusTone = "ok" | "warn" | "danger" | "info" | "neutral";
