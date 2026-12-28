import type { Metadata } from "next";

export const metadata: Metadata = { title: "المشتريات والمخزون | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>المشتريات والمخزون</h1>
      <p className="muted">مطابقة ثلاثية قبل الدفع؛ مخزون بمتوسط مرجّح.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
