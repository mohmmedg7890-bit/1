import { AIChat } from "@/components/AIChat";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "المساعد الذكي | أبو علي AI" };

export default function Page() {
  return (
    <div className="page">
      <h1>المساعد الذكي</h1>
      <p className="muted">إجابات مدعومة بالأدلة فقط؛ ما لا دليل عليه يُطلب صراحة.</p>

      <AIChat />
    </div>
  );
}
