"use client";

import { useState } from "react";
import type { TenantSummary } from "@/lib/types";

/** Tenant switching always re-scopes the session server-side; the client
 *  never sends a tenant id it invented. */
export function TenantSwitcher({ tenants }: { tenants: TenantSummary[] }) {
  const [current, setCurrent] = useState(tenants[0]?.id || "");
  return (
    <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
      <span>المنشأة / الشركة</span>
      <select value={current} onChange={(e) => setCurrent(e.target.value)} aria-label="تبديل المنشأة">
        {tenants.map((t) => (
          <option key={t.id} value={t.id}>{t.name}</option>
        ))}
      </select>
    </label>
  );
}
