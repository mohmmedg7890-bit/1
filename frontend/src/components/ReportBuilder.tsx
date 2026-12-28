"use client";

import { useState } from "react";
import { api } from "@/lib/api";

/** Builds a report through the backend so figures come from the single
 *  ledger path — the browser never computes financial totals itself. */
export function ReportBuilder({ endpoint }: { endpoint: string }) {
  const [period, setPeriod] = useState("2026-10");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>("");
  const [result, setResult] = useState<unknown>(null);

  async function build() {
    setBusy(true);
    setError("");
    try {
      const data = await api.post<unknown>(endpoint, { period });
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "تعذّر بناء التقرير");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="glass-card" aria-label="منشئ التقارير">
      <h3>منشئ التقارير</h3>
      <div style={{ display: "flex", gap: "0.5rem", alignItems: "end", flexWrap: "wrap" }}>
        <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
          <span>الفترة</span>
          <input value={period} onChange={(e) => setPeriod(e.target.value)} dir="ltr" />
        </label>
        <button type="button" className="btn" disabled={busy} onClick={build}>
          {busy ? "جارٍ البناء…" : "بناء التقرير"}
        </button>
      </div>
      {error ? <p role="alert" style={{ color: "var(--danger)" }}>{error}</p> : null}
      {result ? <pre dir="ltr" style={{ overflow: "auto" }}>{JSON.stringify(result, null, 2)}</pre> : null}
    </section>
  );
}
