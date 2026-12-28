import { ImportWizard } from "@/components/ImportWizard";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "القيود اليومية | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>القيود اليومية</h1>
      <p className="muted">استيراد ثم ترحيل متوازن؛ التكرار ممنوع بمفتاح المصدر.</p>

      <ImportWizard title="استيراد بيانات" />
    </div>
  );
}
