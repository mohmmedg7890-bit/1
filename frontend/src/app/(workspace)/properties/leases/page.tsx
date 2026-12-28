import { DataTable } from "@/components/DataTable";
import { StatusBadge } from "@/components/StatusBadge";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "العقود | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>العقود</h1>
      <p className="muted">جداول إيجارات بالتصعيد السنوي وتحصيلات بأعمار الديون.</p>

      <DataTable columns={[{ key: "unit", header: "الوحدة" }, { key: "rent", header: "الإيجار الشهري" }, { key: "status", header: "الحالة", render: (r) => <StatusBadge status={String(r.status)} /> }]} rows={[{ unit: "A1", rent: "3,000.00", status: "ok" }]} />
    </div>
  );
}
