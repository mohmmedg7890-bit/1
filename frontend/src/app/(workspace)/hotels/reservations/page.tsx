import { DataTable } from "@/components/DataTable";
import { StatusBadge } from "@/components/StatusBadge";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "الحجوزات | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الحجوزات</h1>
      <p className="muted">منع التداخل على مستوى الخدمة وقاعدة البيانات.</p>

      <DataTable columns={[{ key: "guest", header: "النزيل" }, { key: "unit", header: "الوحدة" }, { key: "status", header: "الحالة", render: (r) => <StatusBadge status={String(r.status)} /> }]} rows={[{ guest: "نزيل اختبار", unit: "101", status: "confirmed" }]} />
    </div>
  );
}
