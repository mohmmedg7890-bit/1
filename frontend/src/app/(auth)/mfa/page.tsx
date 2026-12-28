"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, ApiError } from "@/lib/api";

export default function MfaPage() {
  const router = useRouter();
  const [code, setCode] = useState("");
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api.post("/identity/mfa/verify", { code });
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "رمز التحقق غير صحيح");
    }
  }

  return (
    <main className="page" style={{ maxWidth: 420 }}>
      <h1>التحقق بخطوتين</h1>
      <p className="muted">أدخل رمز تطبيق المصادقة. هذه الخطوة بشرية دائماً ولا يمكن تجاوزها.</p>
      <form onSubmit={submit} className="glass-card" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
        <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
          <span>رمز التحقق</span>
          <input dir="ltr" inputMode="numeric" required value={code} onChange={(e) => setCode(e.target.value)} autoComplete="one-time-code" />
        </label>
        {error ? <p role="alert" style={{ color: "var(--danger)", margin: 0 }}>{error}</p> : null}
        <button type="submit" className="btn">تأكيد</button>
      </form>
    </main>
  );
}
