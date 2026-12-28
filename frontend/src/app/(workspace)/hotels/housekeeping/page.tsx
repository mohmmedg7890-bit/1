import type { Metadata } from "next";

export const metadata: Metadata = { title: "التدبير الفندقي | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>التدبير الفندقي</h1>
      <p className="muted">حالات الوحدة: متسخة ← تنظيف ← مفحوصة ← متاحة.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
