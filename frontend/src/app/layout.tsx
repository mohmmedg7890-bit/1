import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "أبو علي AI | Abu Ali AI",
  description: "منصة الأعمال والضرائب للمكلف السعودي — تجهيز، مراجعة بشرية، تقديم، أرشفة",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ar" dir="rtl">
      <body>
        <a className="skip-link" href="#main">تخطَّ إلى المحتوى</a>
        {children}
      </body>
    </html>
  );
}
