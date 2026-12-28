import type { Metadata } from "next";

export const metadata: Metadata = { title: "الفنادق | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الفنادق</h1>
      <p className="muted">تشغيل الوحدات والحجوزات والإغلاق الليلي.</p>

      <section className="glass-card"><p className="muted">اختر قسماً من القائمة الجانبية.</p></section>
    </div>
  );
}
