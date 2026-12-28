import type { Metadata } from "next";

export const metadata: Metadata = { title: "الإيواء السياحي | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الإيواء السياحي</h1>
      <p className="muted">التراخيص والتصنيف والرصد والرسوم المعتمدة فقط.</p>

      <section className="glass-card"><p className="muted">اختر قسماً من القائمة الجانبية.</p></section>
    </div>
  );
}
