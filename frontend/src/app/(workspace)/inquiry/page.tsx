import type { Metadata } from "next";
import { CommandsGuide } from "@/components/CommandsGuide";

export const metadata: Metadata = { title: "الاستعلام | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>الاستعلام</h1>
      <p className="muted">
        مرجع الاستعلام السريع عن أوامر تشغيل Abu Ali AI — الإصدار 1.0 (28 ديسمبر 2026):
        ابحث برقم الأمر مثل <span dir="ltr">ABU-049</span> أو بأي كلمة من نصه، ثم انسخه جاهزًا للاستخدام.
        هذه تعليمات تشغيلية باللغة الطبيعية وليست أوامر Terminal، وأثرها الفعلي يتوقف على
        الأدوات والصلاحيات المتاحة والمثبتة.
      </p>
      <CommandsGuide />
    </div>
  );
}
