import type { Metadata } from "next";

export const metadata: Metadata = { title: "الإعدادات | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الإعدادات</h1>
      <p className="muted">اللغة والمنشأة ومفتاح الإيقاف وحدود الإجراءات.</p>

      <section className="glass-card" style={{ display: "flex", flexDirection: "column", gap: "0.75rem", maxWidth: 520 }}>
        <label>اللغة
          <select defaultValue="ar" aria-label="اللغة">
            <option value="ar">العربية (RTL)</option>
            <option value="en">English (LTR)</option>
          </select>
        </label>
        <p className="muted">مفتاح الإيقاف العام متاح للمالك فقط من صفحة المهام/الحوكمة.</p>
      </section>
    </div>
  );
}
