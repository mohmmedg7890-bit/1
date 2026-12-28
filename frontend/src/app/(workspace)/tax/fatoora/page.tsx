import type { Metadata } from "next";

export const metadata: Metadata = { title: "فاتورة (FATOORA) | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>فاتورة (FATOORA)</h1>
      <p className="muted">حالة التخليص/الإبلاغ وسلسلة الهاش والاستجابات المؤرشفة.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
