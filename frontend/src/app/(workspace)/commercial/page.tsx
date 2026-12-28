import type { Metadata } from "next";

export const metadata: Metadata = { title: "التجاري والتسويق | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>التجاري والتسويق</h1>
      <p className="muted">تسعير بحدود هامش، تنبؤات بسيناريوهات معلنة، سمعة موثّقة.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
