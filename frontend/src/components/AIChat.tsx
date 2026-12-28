"use client";

import { useState } from "react";
import { api } from "@/lib/api";

interface ChatLine {
  role: "user" | "assistant";
  text: string;
}

/** Assistant answers cite evidence; unsupported claims are refused by the backend. */
export function AIChat() {
  const [lines, setLines] = useState<ChatLine[]>([
    { role: "assistant", text: "أهلاً. اسأل عن بيانات منشأتك؛ سأجيب من الأدلة أو أطلب ما ينقص." },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  async function send() {
    const question = input.trim();
    if (!question || busy) return;
    setInput("");
    setLines((prev) => [...prev, { role: "user", text: question }]);
    setBusy(true);
    try {
      const data = await api.post<{ answer?: string; message_ar?: string }>("/ai/chat", { question });
      setLines((prev) => [
        ...prev,
        { role: "assistant", text: data.answer || data.message_ar || "لا توجد إجابة مدعومة بالأدلة حالياً." },
      ]);
    } catch {
      setLines((prev) => [
        ...prev,
        { role: "assistant", text: "تعذّر الوصول للمساعد الآن. جرّب لاحقاً — لن أخترع إجابة." },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="glass-card" aria-label="المساعد الذكي" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
      <div aria-live="polite" style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {lines.map((line, i) => (
          <div
            key={i}
            style={{
              alignSelf: line.role === "user" ? "flex-start" : "flex-end",
              background: line.role === "user" ? "var(--peach-100)" : "var(--surface-strong)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius-md)",
              padding: "0.5rem 0.75rem",
              maxWidth: "85%",
            }}
          >
            {line.text}
          </div>
        ))}
      </div>
      <div style={{ display: "flex", gap: "0.5rem" }}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") void send();
          }}
          placeholder="اكتب سؤالك…"
          aria-label="سؤالك للمساعد"
          style={{ flex: 1 }}
        />
        <button type="button" className="btn" disabled={busy || !input.trim()} onClick={() => void send()}>
          إرسال
        </button>
      </div>
    </section>
  );
}
