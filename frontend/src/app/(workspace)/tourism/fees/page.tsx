import type { Metadata } from "next";

export const metadata: Metadata = { title: "الرسوم | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الرسوم</h1>
      <p className="muted">لا رسم دون قاعدة معتمدة بمصدر رسمي وتاريخ نفاذ.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
