import type { Metadata } from "next";

export const metadata: Metadata = { title: "التدقيق | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>التدقيق</h1>
      <p className="muted">سجل append-only بسلسلة هاش وإخفاء أسرار.</p>

      <section className="glass-card"><p className="muted">تُبنى هذه الشاشة على واجهات الوحدة الخلفية؛ عند غياب البيانات تظهر فجوة صريحة بدل أصفار مختلقة.</p></section>
    </div>
  );
}
