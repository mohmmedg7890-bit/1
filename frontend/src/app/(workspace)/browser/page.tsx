import { StatusBadge } from "@/components/StatusBadge";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "المتصفح المحلي | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>المتصفح المحلي</h1>
      <p className="muted">تشخيص فقط: قراءة وأدلة. الخطوات الحساسة يدوية حصراً.</p>

      <section className="glass-card">
        <p>الوضع الحالي: <StatusBadge status="info" label="تشخيص فقط" /></p>
        <p className="muted">التنفيذ الرسمي يعمل على جهاز المشغّل: وكيل Firefox التشخيصي (desktop/browser_agent) ومتصفح Chromium الجديد (desktop/abu_ali_browser). هذه الصفحة تعرض الحالة والتعليمات فقط؛ أزرار التنفيذ معطّلة هنا.</p>
        <button type="button" className="btn" disabled>تنفيذ (معطّل في الواجهة السحابية)</button>
      </section>
    </div>
  );
}
