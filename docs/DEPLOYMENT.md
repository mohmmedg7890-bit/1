# التشغيل والنشر

- محلي: `docker compose up` (Postgres 16، Redis 7، API، Worker، Web) — انظر compose.yaml.
- اختبار: `docker compose -f compose.test.yaml up` (منافذ معزولة).
- بديل الاستضافة: Render Blueprint (render.yaml) اختياري.
- الأسرار من البيئة فقط (.env.example بأسماء المتغيرات).
- النشر: staging تلقائي عند الدمج؛ إنتاج يدوي بموافقات بيئة وفحوص دخان (`.github/workflows`).
- النسخ: يومية 03:00 مشفرة AES-256 + اختبار استعادة ربع سنوي (infra/backup-policy.yaml).

