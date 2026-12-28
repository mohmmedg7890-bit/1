import { DataTable } from "@/components/DataTable";
import { StatusBadge } from "@/components/StatusBadge";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "الفوترة | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الفوترة</h1>
      <p className="muted">مسودات تتحول لإصدارات مقفلة؛ الإشعارات بسقف تراكمي.</p>

      <DataTable columns={[{ key: "number", header: "الرقم" }, { key: "total", header: "الإجمالي" }, { key: "status", header: "الحالة", render: (r) => <StatusBadge status={String(r.status)} /> }]} rows={[{ number: "INV-2026-000001", total: "11,500.00", status: "paid" }]} />
    </div>
  );
}
