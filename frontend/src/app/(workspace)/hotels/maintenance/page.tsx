import type { Metadata } from "next";

export const metadata: Metadata = { title: "الصيانة | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الصيانة</h1>
      <p className="muted">طلبات قد تحجب الوحدة عن البيع عند الحاجة.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
