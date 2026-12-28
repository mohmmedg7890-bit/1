import type { Metadata } from "next";

export const metadata: Metadata = { title: "المحاسبة | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>المحاسبة</h1>
      <p className="muted">شجرة الحسابات والدفتر — مصدر الحقيقة المالي الوحيد.</p>

      <section className="glass-card"><p className="muted">اختر قسماً من القائمة الجانبية.</p></section>
    </div>
  );
}
