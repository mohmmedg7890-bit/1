import type { Metadata } from "next";

export const metadata: Metadata = { title: "الضرائب | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الضرائب</h1>
      <p className="muted">نظرة شاملة على الإقرارات والمواعيد والمخاطر.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
