import { ImportWizard } from "@/components/ImportWizard";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "المستندات | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>المستندات</h1>
      <p className="muted">رفع آمن، تصنيف، استخراج، ومراجعة بشرية قبل الترحيل.</p>

      <ImportWizard title="استيراد بيانات" />
    </div>
  );
}
