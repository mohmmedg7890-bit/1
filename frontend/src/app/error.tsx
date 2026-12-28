"use client";

export default function ErrorPage({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <main className="page" role="alert">
      <h1>حدث خطأ</h1>
      <p className="muted">{error.message}</p>
      <div>
        <button className="btn" onClick={() => reset()}>إعادة المحاولة</button>
      </div>
    </main>
  );
}
