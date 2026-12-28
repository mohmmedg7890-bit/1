import type { Metadata } from "next";

export const metadata: Metadata = { title: "لوحة التحكم | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>لوحة التحكم</h1>
      <p className="muted">مؤشرات مجمّعة من الدفتر والوحدات التشغيلية؛ الفجوات تظهر كما هي.</p>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(220px,1fr))", gap: "1rem" }}>
        {["الإيرادات", "صافي الضريبة المستحقة", "النقدية", "الإشغال"].map((label) => (
          <section key={label} className="glass-card">
            <h3>{label}</h3>
            <p className="muted">— بانتظار البيانات من الدفتر (لا تقدير)</p>
          </section>
        ))}
      </div>
    </div>
  );
}
