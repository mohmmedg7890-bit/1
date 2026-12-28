import { ApprovalDialog } from "@/components/ApprovalDialog";
import { EvidencePanel } from "@/components/EvidencePanel";
import { StatusBadge } from "@/components/StatusBadge";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "إقرارات القيمة المضافة | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>إقرارات القيمة المضافة</h1>
      <p className="muted">تحضير ← اعتماد بشري ← تقديم يدوي عبر البوابة ← إيصال.</p>

      <section className="glass-card">
        <p>الحالة بدون إيصال زاتكا: <StatusBadge status="danger" label="لم يُقدَّم" /></p>
        <p className="muted">التقديم يدوي عبر بوابة زاتكا (نفاذ) بعد الاعتماد البشري؛ يُسجَّل مرجع الإيصال هنا.</p>
      </section>
      <ApprovalDialog open={false} title="اعتماد الإقرار" amount="" snapshotHash="" />
      <EvidencePanel items={[]} />
    </div>
  );
}
