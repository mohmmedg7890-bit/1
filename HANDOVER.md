# نقطة الاستئناف — HANDOVER

> اقرأ هذا الملف أولًا في أي جلسة جديدة، ثم الملفات بالترتيب أدناه.
> آخر تحديث: 2026-12-28.

## أين توقفنا بالضبط

- `main` مدمج بالكامل حتى **PR #7** ‏(`906523c`): المنصة + متصفح Chromium + صفحة الاستعلام + إصلاح ESLint + إصلاحات حيّة + تقوية الجسر + التنقل الحي.
- اكتمل **E4** (PostgreSQL حي) في PR لاحق: هجرات 001↔012 حيًا على PG 16.16، RLS، قيد استبعاد، append-only، تدريب نسخ/استرجاع مشفر — وأُصلح B-18 (غياب `alembic.ini`) وB-19 (عمودا created_at ساقطان صامتًا). التفاصيل: TEST_REPORT §6.
- **شريحة E2 الأولى اكتملت**: تغطية الـ backend ‏21.7% ← ‏65.5%‏ (117 اختبارًا جديدًا، المجموعة 246 خضراء بكل الإعدادات بما فيها DSN حي)؛ أُصلح B-20 (أخطاء HTTP كانت 500) وB-21 (تداخل UnitOfWork عبر نسخ مستقلة). E2 يبقى جزئيًا: المتبقي ~2514 سطرًا منطقيًا نحو ≥90% — التفاصيل TEST_REPORT §7.
- شجرة العمل نظيفة؛ لا PRs مفتوحة؛ لا اختبارات حمراء معروفة.

## ترتيب القراءة عند الاستئناف

1. `PROJECT_STATE.json` — النسب والحالة المقاسة في دقيقتين
2. `REQUIREMENTS_MATRIX.md` — ماذا اكتمل وماذا بقي (E2..E5, A7)
3. `MASTER_PLAN.md` — الأولويات P0/P1/P2
4. `BUG_TRACKER.md` — ما أُصلح وكيف (لا تعِد فتح ما سُدّ)
5. `DECISIONS_LOG.md` — لماذا قُرّر كل شيء
6. `PROJECT_MEMORY.md` — السياق الكامل وقواعد الأمان
7. `TEST_REPORT.md` — أرقام الاختبارات وكيفية إعادة تشغيلها

## كيف تشغّل كل شيء (من جذر المستودع)

```bash
# الاختبارات
PYTHONPATH=src:backend python3 -m unittest discover -s tests -t .          # 129
PYTHONPATH=. python3 -m unittest discover -s desktop/abu_ali_browser/tests -t .  # 81

# بوابات الجودة
python3 scripts/check_migrations.py && python3 scripts/check_module_boundaries.py

# الواجهة
cd frontend && npm run build && npm run lint && npm run typecheck

# متصفح أبو علي — تشخيص
python3 -m desktop.abu_ali_browser.desktop_app.main --check-url https://zatca.gov.sa/x
python3 -m desktop.abu_ali_browser.desktop_app.main --diagnose-file page.html

# جسر المشغّل + التنقل الحي (يتطلب Chromium على جهازك)
pip install playwright && playwright install chromium
python3 -m desktop.abu_ali_browser.desktop_app.main --serve   # http://127.0.0.1:8765
```

## غرائب البيئات التي ستواجهك (موثّقة حتى لا تُعاد اكتشافها)

- **حاويات بلا وصول لشبكة CDN**: تنزيل متصفحات Playwright الرسمي قد يكون محجوبًا؛ في جلسة 2026-12-28 جُمع Chromium من حزمة npm ‏(`@sparticuz/chromium`) + مكتبات NSS/NSPR من مستودع GitHub عبر codeload في `/tmp` — طريقة تجريبية فقط، لا تُحمل في المستودع (D-07).
- **PostgreSQL في حاوية مقيدة الشبكة**: حزمة PyPI ‏`pgserver` وحدها ناقصة (بلا contrib مثل `btree_gist` الذي تحتاجه هجرة 006)؛ الحل الكامل حزمة npm ‏`@embedded-postgres/linux-x64` للخادم + عميل pgserver + روابط SONAME لمكتبات الحزمة (`libicu*.so.60` و`libpq.so.5`) في `LD_LIBRARY_PATH` — الطريقة الكاملة بـ D-11.
- **إعادة تشغيل عنقود E4**: `LD_LIBRARY_PATH=/tmp/pgnpm/x/package/native/lib /tmp/pgnpm/x/package/native/bin/pg_ctl -D /tmp/pgdata_e4_full -l /tmp/pg_e4_full.log -o "-k /tmp/pgdata_e4_full -c listen_addresses=''" start` ثم `ABU_ALI_TEST_POSTGRES_DSN="postgresql://postgres@/abu_store2?host=/tmp/pgdata_e4_full"` — يحوّل المجموعة الكاملة إلى متخطى 2 فقط (config3).
- **إطلاق Chromium كـ root/داخل حاوية**: المحرك يضيف `--no-sandbox` تلقائيًا عند euid=0 أو `ABU_ALI_BROWSER_NO_SANDBOX=1`.
- **Playwright sync API أحادي الخيط**: أي خادم متعدد الخيوط يجب أن يفوّض عمل المتصفح لخيط عامل واحد (نموذج `_LiveWorker` في الجسر).
- **اختبارات حية تتخطى بصمت**: غياب `ABU_ALI_CHROMIUM_PATH`/Playwright يجعل 11 اختبارًا تتخطى — تحقق من عدد المتخطاة قبل الادعاء بأن الحيّ مرّ.

## أنسب نقطة عمل تالية (من MASTER_PLAN)

1. ~~**P0/E4**~~ ✅ اكتمل — لإعادة التشغيل محليًا: ثبّت PostgreSQL (أو `@embedded-postgres/linux-x64` من npm للحاوية المقيدة)، أنشئ قاعدة disposable، ثم `ABU_ALI_DATABASE_URL=postgresql+psycopg://... alembic -c backend/alembic.ini upgrade head` و`ABU_ALI_TEST_POSTGRES_DSN=...` لاختباري المستودع الحيّين
2. **P0/E2 (شريحة ثانية)**: منطق خدمات المجالات المتبقي بترتيب الخطورة: `integrations/zatca/fatoora_client` و`webhooks` ومحولات الحجز، ثم `accounting/reconciliation` و`receivables/payables` و`payment_allocations`، ثم `taxation/tax_calendar` و`return_review` و`input_eligibility`، ثم `hospitality/folios` و`guest_services` و`reservation_service`، و`procurement/three_way_match` و`investment/returns` و`analytics/anomaly_detection` — قياس قبل/بعد إلزامي كما في الشريحة الأولى
3. **P0/A7**: onboarding بوابة FATOORA (يتطلب بيانات اعتماد من بيئة المالك)

## قاعدة الاستئناف الذهبية

لا تعِد تنفيذ ما هو مكتمل ومختبر. ابدأ من البنود المفتوحة في المصفوفة،
وحدّث ملفات الذاكرة التسعة قبل إنهاء كل مرحلة (بروتوكول `AGENTS.md`).
