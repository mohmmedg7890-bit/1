import { ReportBuilder } from "@/components/ReportBuilder";
import { EvidencePanel } from "@/components/EvidencePanel";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "القوائم المالية | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>القوائم المالية</h1>
      <p className="muted">قوائم مشتقة من الدفتر حصراً.</p>

      <ReportBuilder endpoint="/reporting/build" />
      <EvidencePanel items={[]} />
    </div>
  );
}
