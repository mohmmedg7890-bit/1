import { DataTable } from "@/components/DataTable";
import { StatusBadge } from "@/components/StatusBadge";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "المهام والاعتمادات | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>المهام والاعتمادات</h1>
      <p className="muted">اعتمادات بشرية بمحتوى مجمّد — المُعدّ لا يعتمد عمله.</p>

      <DataTable columns={[{ key: "task", header: "المهمة" }, { key: "status", header: "الحالة", render: (r) => <StatusBadge status={String(r.status)} /> }]} rows={[{ task: "اعتماد إقرار أكتوبر", status: "pending" }, { task: "ترحيل قيود اليوم", status: "ok" }]} />
    </div>
  );
}
