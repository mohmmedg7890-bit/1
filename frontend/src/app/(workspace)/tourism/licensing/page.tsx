import type { Metadata } from "next";

export const metadata: Metadata = { title: "التراخيص | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>التراخيص</h1>
      <p className="muted">تتبع الانتهاء والتنبيهات المبكرة.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
