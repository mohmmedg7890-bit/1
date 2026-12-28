import { DataTable } from "@/components/DataTable";
import { StatusBadge } from "@/components/StatusBadge";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "المطابقات | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>المطابقات</h1>
      <p className="muted">مطابقات بنك وصندوق وبطاقات وقنوات بمقترحات تحتاج مراجعة.</p>

      <DataTable columns={[{ key: "source", header: "المصدر" }, { key: "diff", header: "الفرق" }, { key: "status", header: "الحالة", render: (r) => <StatusBadge status={String(r.status)} /> }]} rows={[{ source: "البنك", diff: "0.00", status: "ok" }, { source: "القنوات", diff: "50.00", status: "warn" }]} />
    </div>
  );
}
