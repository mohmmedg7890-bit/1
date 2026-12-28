import type { Metadata } from "next";

export const metadata: Metadata = { title: "جاهزية التفتيش | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>جاهزية التفتيش</h1>
      <p className="muted">مخالفات حرجة ومستندات مفقودة تمنع الجاهزية.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
