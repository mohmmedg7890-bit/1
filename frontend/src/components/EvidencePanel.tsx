import type { EvidenceRef } from "@/lib/types";

/** Every figure links to its evidence; gaps are shown, never hidden. */
export function EvidencePanel({ items }: { items: EvidenceRef[] }) {
  if (!items.length) {
    return (
      <section className="glass-card" aria-label="الأدلة">
        <h3>الأدلة</h3>
        <p className="muted">لا أدلة مرفقة — النتيجة غير موثّقة بعد.</p>
      </section>
    );
  }
  return (
    <section className="glass-card" aria-label="الأدلة">
      <h3>الأدلة</h3>
      <ul>
        {items.map((item, i) => (
          <li key={i}>
            <strong>{item.kind}</strong>: {item.ref}
            {item.detail ? <span className="muted"> — {item.detail}</span> : null}
          </li>
        ))}
      </ul>
    </section>
  );
}
