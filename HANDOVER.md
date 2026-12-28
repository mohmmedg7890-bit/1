# نقطة الاستئناف — HANDOVER

> اقرأ هذا الملف أولًا في أي جلسة جديدة، ثم الملفات بالترتيب أدناه.
> آخر تحديث: 2026-12-28.

## أين توقفنا بالضبط

- `main` مدمج بالكامل حتى **PR #7** ‏(`906523c`): المنصة + متصفح Chromium + صفحة الاستعلام + إصلاح ESLint + إصلاحات حيّة + تقوية الجسر + التنقل الحي.
- هذا الـ PR (ملفات الذاكرة) هو التالي مباشرة بعد #7.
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
- **إطلاق Chromium كـ root/داخل حاوية**: المحرك يضيف `--no-sandbox` تلقائيًا عند euid=0 أو `ABU_ALI_BROWSER_NO_SANDBOX=1`.
- **Playwright sync API أحادي الخيط**: أي خادم متعدد الخيوط يجب أن يفوّض عمل المتصفح لخيط عامل واحد (نموذج `_LiveWorker` في الجسر).
- **اختبارات حية تتخطى بصمت**: غياب `ABU_ALI_CHROMIUM_PATH`/Playwright يجعل 11 اختبارًا تتخطى — تحقق من عدد المتخطاة قبل الادعاء بأن الحيّ مرّ.

## أنسب نقطة عمل تالية (من MASTER_PLAN)

1. **P0/E4**: تشغيل على PostgreSQL حي حقيقي (هجرات + استعادة `scripts/restore_test.sh`)
2. **P0/E2**: رفع تغطية الـ backend باختبارات معالجات للمسارات الحرجة
3. **P0/A7**: onboarding بوابة FATOORA (يتطلب بيانات اعتماد من بيئة المالك)

## قاعدة الاستئناف الذهبية

لا تعِد تنفيذ ما هو مكتمل ومختبر. ابدأ من البنود المفتوحة في المصفوفة،
وحدّث ملفات الذاكرة التسعة قبل إنهاء كل مرحلة (بروتوكول `AGENTS.md`).
