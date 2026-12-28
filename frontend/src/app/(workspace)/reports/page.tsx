import { ReportBuilder } from "@/components/ReportBuilder";
import { EvidencePanel } from "@/components/EvidencePanel";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "التقارير | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>التقارير</h1>
      <p className="muted">تقارير موحّدة من مسار حسابي واحد مع سجل أدلة.</p>

      <ReportBuilder endpoint="/reporting/build" />
      <EvidencePanel items={[]} />
    </div>
  );
}
