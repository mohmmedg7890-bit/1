import type { Metadata } from "next";

export const metadata: Metadata = { title: "تقويم الإشغال | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>تقويم الإشغال</h1>
      <p className="muted">عرض الإشغال عبر الأيام والوحدات.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
