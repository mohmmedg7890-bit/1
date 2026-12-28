# 🧠 Abu Ali AI — الدورة الضريبية الكاملة (ضريبة القيمة المضافة)

وحدة برمجية تجمع بيانات الضريبة من **ERP / فواتير المشتريات والمبيعات /
كشوف البنك**، وتحتسب **صافي الضريبة المستحقة**، وتكتشف الأخطاء، وتجهّز
تقريراً للمدير المالي — ثم تنتظر **اعتماده البشري الإلزامي** قبل أي
تقديم يدوي عبر بوابة ZATCA. لا يقدّم هذا النظام إقراراً تلقائياً:
لا يوجد API عام معلن لتقديم الإقرار، والتقديم يبقى عبر
[zatca.gov.sa](https://zatca.gov.sa) بحساب المنشأة عبر النفاذ (Nafath).

> **الحالة:** MVP شغال ومُختبَر (Python 3.11+، بدون أي تبعيات خارجية).
> نموذج قاعدة البيانات كامل في `db/schema.sql` (SQLite) و
> `db/schema.postgres.sql` (PostgreSQL إنتاجي)، والتطبيق ينفّذ مجموعة MVP
> منه عبر كلا المحركين، مع محولات ERP حية لـ QuickBooks وOdoo وSAP وREST عام
> (تحتاج تحققاً على بيئة اختبارية بنظامك قبل الإنتاج — انظر docs/ERP_ADAPTERS.md).

## الدورة في خمس مراحل (والكود المقابل لكل مرحلة)

| # | المرحلة | أين في الكود |
|---|---|---|
| 1️⃣ | جمع البيانات تلقائياً (ERP/FATOORA/بنك — CSV أو JSON أو محول API حي) | `src/abu_ali_tax/ingest.py` + `src/abu_ali_tax/adapters/` |
| 2️⃣ | المعالجة والاحتساب: **صافي الضريبة = ضريبة المخرجات − ضريبة المدخلات القابلة للخصم**، تصنيف خاضعة/صفرية/معفاة، كشف أخطاء | `engine.py` + `validation.py` |
| 3️⃣ | تجهيز الإقرار: ملخص تنفيذي + جدول تفصيلي + مخاطر + تنبيه استحقاق | `report.py` |
| 4️⃣ | المراجعة والاعتماد البشري (بوابة لا يمكن تجاوزها؛ الاعتماد محظور مع أخطاء مفتوحة إلا بتجاوز مكتوب مسجّل) | `workflow.py` |
| 5️⃣ | الأرشفة: إشعار الاستلام، سجل تدقيق، مطابقة بنكية بتأكيد بشري | `store.py` |

📐 الوثائق المعمارية: [مخطط تدفق البيانات](docs/DATA_FLOW.md) ·
[نموذج قاعدة البيانات](docs/DATABASE_MODEL.md) ·
[محولات ERP الحية](docs/ERP_ADAPTERS.md) ·
[التكامل مع ZATCA](docs/ZATCA_INTEGRATION.md)

## التشغيل السريع

لا تثبيت لازم للتجربة (يعمل بـ `PYTHONPATH=src`)، أو ثبّت الحزمة بـ
`pip install -e .` لتحصل على أمر `abu-ali-tax`:

```bash
# 1) التحقق من شكل الرقم الضريبي السعودي (15 رقماً يبدأ وينتهي بـ 3)
PYTHONPATH=src python -m abu_ali_tax validate-vat 310055501200003

# 2) احتساب فترة أكتوبر 2026 من ملفي المثال وتوليد التقرير
PYTHONPATH=src python -m abu_ali_tax calculate \
  --sales examples/sales.csv --purchases examples/purchases.csv \
  --period-start 2026-10-01 --period-end 2026-10-31 \
  --company "شركة المثال" \
  --report out/report.md --json out/result.json --csv-lines out/lines.csv
```

**النتيجة المتوقعة لملفي المثال** (محسوبة يدوياً ومُثبتة بالاختبارات):
ضريبة مخرجات `15,000 − 750 (إشعار دائن) = 14,250`، ضريبة مدخلات قابلة
للخصم `12,000` (فاتورة `INV-P-002` بقيمة 3,000 مستبعدة لأن موردها بدون
رقم ضريبي — وتظهر كخطأ 🔴 في التقرير)، **الصافي المستحق = 2,250 ر.س**.
الأمر يرجع بخروج `1` عند وجود أخطاء مُكتشفة لتنبيه الأتمتة الخارجية.

```bash
# 3) الاختبارات (57 اختباراً، بدون تبعيات)
PYTHONPATH=src python -m unittest discover -s tests -v
# أو بعد التثبيت: python -m pytest   (يقرأ إعدادات pyproject.toml)
```

### جلب البيانات من ERP حي (QuickBooks / Odoo / SAP / REST عام)

```bash
# الاعتماد من البيئة فقط — انسخ .env.example إلى مخزن أسرارك واملأه هناك
abu-ali-tax fetch-erp --erp odoo \
  --period-start 2026-10-01 --period-end 2026-10-31 --out fetched.json
abu-ali-tax calculate --invoices fetched.json \
  --period-start 2026-10-01 --period-end 2026-10-31 --report out/report.md
```

ثم SQLite مقابل PostgreSQL بنفس واجهة التخزين (بيانات الاعتماد من البيئة):

```python
from abu_ali_tax.store import TaxStore

with TaxStore.postgres_dsn() as store:        # ABU_ALI_POSTGRES_DSN
    store.save_invoice(invoice)               # ينطبق نفس كود SQLite تماماً
# بديل: pip install "psycopg[binary]" ثم psql -f db/schema.postgres.sql للنموذج الإنتاجي الكامل
```

التفاصيل وخريطة الحقول لكل نظام وتحذيرات التحقق: [docs/ERP_ADAPTERS.md](docs/ERP_ADAPTERS.md).

## هيكل المشروع

```
├── docs/
│   ├── DATA_FLOW.md            # مخطط تدفق البيانات (مستويات −1/0/1)
│   ├── DATABASE_MODEL.md       # نموذج البيانات و ERD
│   ├── ERP_ADAPTERS.md         # محولات ERP الحية: اعتماد، خرائط حقول، تحقق
│   └── ZATCA_INTEGRATION.md    # ما هو مؤكد في تكامل ZATCA وما يحتاج تحققاً
├── db/schema.sql               # DDL كامل (SQLite)
├── db/schema.postgres.sql      # DDL كامل للإنتاج (PostgreSQL 15+: NUMERIC، IDENTITY، سجل تدقيق إلحاقي)
├── examples/                   # sales.csv / purchases.csv (بيانات تجريبية بحساب موثّق)
├── src/abu_ali_tax/
│   ├── models.py               # Invoice / تصنيفات / Decimal money
│   ├── validation.py           # شكل الرقم الضريبي (BR-KSA-40) — فحص شكل رسمي فقط
│   ├── ingest.py               # محولات CSV/JSON عربية-إنجليزية + بنك + عقد ERP
│   ├── adapters/               # محولات حية: QuickBooks + Odoo + SAP OData + REST عام (stdlib)
│   ├── engine.py               # الاحتساب والتدقيق (المعادلة الحاكمة أعلاه)
│   ├── report.py               # تقرير Markdown/JSON/CSV للمدير المالي
│   ├── workflow.py             # آلة حالات الاعتماد البشري → التقديم اليدوي
│   ├── store.py                # SQLite/PostgreSQL: مستندات، لقطات إقرار، مطابقة، سجل تدقيق
│   └── cli.py                  # validate-vat / fetch-erp / calculate
├── tests/                      # validation, engine, workflow, store/ingest/report, adapters, postgres
├── backend/app/                # Modular Monolith (انظر docs/ARCHITECTURE.md وdocs/ADR/)
├── frontend/                   # Next.js — Peach Glass، RTL/LTR
└── desktop/
    ├── browser_agent/          # وكيل متصفح Firefox التشخيصي المحلي
    └── abu_ali_browser/        # أبو علي براوزر (Chromium): 19 طبقة — تشخيص افتراضياً وتنفيذ مصرح به
```

## قرارات وحدود مهمة (اقرأها قبل التشغيل الإنتاجي)

- **الرقم الضريبي:** الفحص هنا شكلي (15 رقماً 3…3)؛ لا خوارزمية رقم تحقق
  رسمية منشورة. تأكد من قيام تسجيل أي مورد عبر بوابة ZATCA قبل خصم
  ضريبته — ولهذا تُستبعد ضريبة المشتريات بدون رقم صحيح افتراضياً.
- **التقديم:** يدوي عبر البوابة بعد اعتماد بشري. قناة API الإقرار
  مرفوضة في الكود وقاعدة البيانات إلى أن تُعلن رسمياً.
- **المبالغ:** `Decimal` دائماً (لا float)، تقريب لأقرب هللة (HALF_UP)،
  إشعارات الدائن تُدخَل موجبة وإشارتها من نوع المستند.
- **البيانات الحقيقية لا تُرفع لهذا المستودع العام:** `.env` وملفات
  البيانات وقواعد البيانات المحلية في `.gitignore` — بيانات الاعتماد
  من البيئة/مخزن أسرار فقط.
- **التحقق الدوري:** عتبات الموجات ودورية التقديم والمواعيد
  تتغير بقرارات الهيئة — راجع [docs/ZATCA_INTEGRATION.md](docs/ZATCA_INTEGRATION.md)
  قبل أي اعتماد تشغيلي.

## التطوير

Python ≥ 3.11، صفر تبعيات تشغيلية. أضف اختباراً لكل قاعدة ضريبية جديدة
في `tests/`، وحدّث `docs/` عند تغيير أي تدفق بيانات أو جدول.
انظر [CONTRIBUTING.md](CONTRIBUTING.md).
