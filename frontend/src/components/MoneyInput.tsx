"use client";

import { useState } from "react";
import { formatMoney } from "@/lib/formatters";

/** Money entry as text (never float math in the browser); shows formatted preview. */
export function MoneyInput({
  label,
  value,
  onChange,
  currency = "SAR",
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  currency?: string;
}) {
  const [focused, setFocused] = useState(false);
  const numeric = Number(value);
  const preview = value && !Number.isNaN(numeric) ? formatMoney(value, "ar", currency) : "";
  return (
    <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
      <span>{label}</span>
      <input
        inputMode="decimal"
        dir="ltr"
        value={value}
        onChange={(e) => onChange(e.target.value.replace(/[^0-9.\-]/g, ""))}
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
        aria-describedby={`${label}-hint`}
      />
      <small id={`${label}-hint`} className="muted" aria-live="polite">
        {focused || !preview ? "أدخل المبلغ نصياً بدقة خانتين عشريتين" : preview}
      </small>
    </label>
  );
}
