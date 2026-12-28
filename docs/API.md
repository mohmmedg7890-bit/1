# عقد API

- التطبيق: FastAPI (`backend/app/main.py`)؛ تجميع المسارات عبر `router.py` (معالجات HANDLERS حسب الوحدة).
- التصدير: `scripts/export_openapi.py` يولّد OpenAPI عند توفر FastAPI.
- المصادقة: جلسات + MFA (TOTP)؛ RBAC حسب الأدوار.
- الأخطاء موحّدة (`core/errors`) مع رسائل عربية/إنجليزية.
- عدم التكرار: مفاتيح idempotency على العمليات الحساسة.
- الصحة: `/health`، والمقاييس `/metrics` (حسب infra/observability.yaml).

