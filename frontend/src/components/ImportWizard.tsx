"use client";

import { useState } from "react";

/** Three-step import: file → preview/validation → confirm. Nothing posts
 *  before an explicit confirmation. */
export function ImportWizard({
  title,
  accept = ".csv,.xlsx,.xml",
  onConfirm,
}: {
  title: string;
  accept?: string;
  onConfirm?: (file: File) => void;
}) {
  const [step, setStep] = useState(0);
  const [file, setFile] = useState<File | null>(null);
  return (
    <section className="glass-card" aria-label={title}>
      <h3>{title}</h3>
      <ol>
        <li aria-current={step === 0 ? "step" : undefined}>اختيار الملف</li>
        <li aria-current={step === 1 ? "step" : undefined}>معاينة والتحقق</li>
        <li aria-current={step === 2 ? "step" : undefined}>تأكيد الاستيراد</li>
      </ol>
      {step === 0 && (
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
          <input
            type="file"
            accept={accept}
            aria-label="ملف الاستيراد"
            onChange={(e) => {
              setFile(e.target.files?.[0] || null);
              setStep(1);
            }}
          />
        </div>
      )}
      {step === 1 && (
        <div>
          <p>الملف: {file?.name}</p>
          <p className="muted">سيتم التحقق من البنية والتوازن وعدم التكرار قبل أي ترحيل.</p>
          <button type="button" className="btn" onClick={() => setStep(2)}>متابعة</button>
        </div>
      )}
      {step === 2 && (
        <div>
          <p>تأكيد استيراد <strong>{file?.name}</strong>؟</p>
          <button
            type="button"
            className="btn"
            onClick={() => {
              if (file) onConfirm?.(file);
              setStep(0);
            }}
          >
            تأكيد الاستيراد
          </button>
        </div>
      )}
    </section>
  );
}
