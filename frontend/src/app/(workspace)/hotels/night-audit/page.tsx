import type { Metadata } from "next";

export const metadata: Metadata = { title: "الإغلاق الليلي | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الإغلاق الليلي</h1>
      <p className="muted">ترحيل رسوم الغرف لليلة الأعمال دون تكرار.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
