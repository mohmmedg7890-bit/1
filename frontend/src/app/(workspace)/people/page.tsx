import type { Metadata } from "next";

export const metadata: Metadata = { title: "الموارد البشرية | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الموارد البشرية</h1>
      <p className="muted">حضور ورواتب بمكونات صريحة واستقطاعات من قواعد معتمدة.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
