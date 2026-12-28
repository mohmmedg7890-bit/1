import Link from "next/link";

const LINKS: Array<[string, string]> = [
  ["/dashboard", "لوحة التحكم"],
  ["/assistant", "المساعد الذكي"],
  ["/inquiry", "الاستعلام"],
  ["/tasks", "المهام والاعتمادات"],
  ["/accounting", "المحاسبة"],
  ["/billing", "الفوترة"],
  ["/tax", "الضرائب"],
  ["/hotels", "الفنادق"],
  ["/properties", "العقارات"],
  ["/tourism", "الإيواء السياحي"],
  ["/commercial", "التجاري والتسويق"],
  ["/investment", "الاستثمار"],
  ["/people", "الموارد البشرية"],
  ["/procurement", "المشتريات"],
  ["/documents", "المستندات"],
  ["/browser", "المتصفح المحلي"],
  ["/reports", "التقارير"],
  ["/integrations", "التكاملات"],
  ["/audit", "التدقيق"],
  ["/settings", "الإعدادات"],
];

export function Sidebar() {
  return (
    <nav className="sidebar" aria-label="التنقل الرئيسي">
      <strong style={{ padding: "0.5rem" }}>أبو علي AI</strong>
      {LINKS.map(([href, label]) => (
        <Link key={href} href={href}>{label}</Link>
      ))}
    </nav>
  );
}
