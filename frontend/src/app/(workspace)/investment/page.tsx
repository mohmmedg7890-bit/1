import type { Metadata } from "next";

export const metadata: Metadata = { title: "دراسات الاستثمار | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>دراسات الاستثمار</h1>
      <p className="muted">NPV/IRR/فترة استرداد وحساسية — فرز لا قرار تلقائي.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
