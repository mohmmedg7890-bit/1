# نموذج قاعدة البيانات (Database Model) — Abu Ali AI

المرجع التنفيذي: [`db/schema.sql`](../db/schema.sql) (DDL كامل، SQLite —
قابل للنقل إلى PostgreSQL). التطبيق الحالي (`store.py`) ينفّذ مجموعة MVP
من الجداول بنفس الأسماء والعلاقات.

## مخطط العلاقات (ERD)

```mermaid
erDiagram
    companies ||--o{ counterparties : "عملاء/موردون"
    companies ||--o{ invoices : "مبيعات/مشتريات"
    companies ||--o{ tax_periods : "فترات"
    companies ||--o{ bank_transactions : "كشوف"
    tax_categories ||--o{ invoices : "يصنّف tax_code"
    counterparties ||--o{ invoices : "طرف المستند"
    tax_periods ||--o{ tax_returns : "إقرار لكل فترة"
    tax_returns ||--o{ tax_return_lines : "لقطة مجمدة"
    tax_returns ||--o{ reviews : "قرارات بشرية"
    tax_returns ||--o{ risk_findings : "مخاطر"
    invoices ||--o{ risk_findings : "مخاطر على مستند"
    invoices ||--o{ invoice_bank_matches : "مطابقة"
    bank_transactions ||--o{ invoice_bank_matches : "مطابقة"
    invoices ||--o{ attachments : "مرفقات"
    tax_returns ||--o{ attachments : "مرفقات"

    companies {
        int id PK
        string legal_name
        string vat_number UK "15 رقماً 3...3"
        string cr_number
        string vat_filing_frequency "monthly|quarterly"
    }
    counterparties {
        int id PK
        int company_id FK
        string kind "customer|supplier"
        string name
        string vat_number "NULL مسموح لـ B2C"
    }
    tax_categories {
        int id PK
        string tax_code UK "STD15|EXP0|EXEMPT"
        string classification "taxable|exempt|zero_rated"
        string vat_rate "0.15"
    }
    invoices {
        int id PK
        int company_id FK
        int counterparty_id FK
        string direction "sales|purchases"
        string doc_type "invoice|credit_note|debit_note"
        string invoice_number
        date invoice_date
        string net_amount "Decimal كنص"
        string vat_amount
        string total_amount
        string tax_code FK
        string classification
        string fatoora_uuid UK
        string fatoora_clearance_status
    }
    bank_transactions {
        int id PK
        date txn_date
        string amount "موقّع: + وارد / − صادر"
        string reference
    }
    invoice_bank_matches {
        int id PK
        int invoice_id FK
        int bank_transaction_id FK
        string matched_by "تأكيد بشري إلزامي"
    }
    tax_periods {
        int id PK
        date period_start
        date period_end
        date filing_due_date
    }
    tax_returns {
        int id PK
        int tax_period_id FK
        string status "draft..archived"
        string output_vat
        string deductible_input_vat
        string net_vat_due "سالب = رصيد دائن مرحّل"
        string filing_channel "manual_portal فقط"
        string filing_reference
        string receipt_reference
    }
    tax_return_lines {
        int id PK
        int tax_return_id FK
        string line_code
        string net_amount
        string vat_amount
    }
    reviews {
        int id PK
        int tax_return_id FK
        string actor
        string action
        string comment
    }
    risk_findings {
        int id PK
        string code
        string severity "error|warning"
        int resolved "0|1"
    }
    audit_log {
        int id PK
        string action
        string entity_type
        int entity_id
        string actor
        string details
    }
```

## كتالوج الجداول
| الجدول | الغرض | قيود مفتاحية |
|---|---|---|
| `companies` | المنشأة المكلّفة | `vat_number` فريد + CHECK شكلي (15 رقماً، يبدأ/ينتهي بـ3) |
| `counterparties` | عملاء/موردون | فريد `(company, kind, name)`؛ الرقم الضريبي nullable (B2C) — وجوده لا يعني قيام التسجيل |
| `tax_categories` | ربط أكواد ERP بالتصنيفات | `tax_code` فريد؛ مصدره في الكود: `TAX_CODE_MAP` |
| `invoices` | مستندات المبيعات/المشتريات | فهارس: فترة+اتجاه، تكرار، `fatoora_uuid` فريد؛ الإجمالي مفروض `net+vat` في المحرك |
| `bank_transactions` / `invoice_bank_matches` | كشوف ومطابقة | فريد `(invoice, bank_tx)`؛ `matched_by` إلزامي (لا مطابقة صامتة) |
| `tax_periods` / `tax_returns` | الفترات والإقرارات | حالة مقيدة CHECK؛ `filing_channel` يدوي فقط بقاعدة بيانات أيضاً |
| `tax_return_lines` | لقطة مجمدة عند الاحتساب | لا تتغير بعد التقديم مهما تغيرت الفواتير |
| `reviews` | قرارات المدير المالي | فاعل + فعل + تعليق + وقت (رفض/تجاوز الأخطاء بسبب مسجل) |
| `risk_findings` | نتائج تدقيق المحرك | شدة مقيدة؛ ربط اختياري بإقرار/فاتورة |
| `attachments` | مرفقات داعمة (إشعارات، كشوف) | `sha256` للتحقق من سلامة الملف |
| `audit_log` | سجل تدقيق إلحاقي | يُمنع UPDATE/DELETE تشغيلياً — يُبنى عليه الامتثال |

## PostgreSQL (الإنتاج) — `db/schema.postgres.sql`
النسخة الإنتاجية الكاملة تستبدل المبالغ النصية بـ `NUMERIC(15,2)`،
والتواريخ بـ `DATE`/`TIMESTAMPTZ`، والمفاتيح بـ `BIGINT GENERATED ALWAYS
AS IDENTITY`، وتضيف: قيد شكلي للرقم الضريبي، `ON DELETE RESTRICT`،
تعليقات على الجداول، وقاعدة `prevent_audit_mutation` التي تمنع
UPDATE/DELETE على `audit_log` في طبقة القاعدة ذاتها.
التطبيق (`TaxStore`) يدعم المحركين بواجهة واحدة:
`TaxStore(path)` لـ SQLite، و`TaxStore.postgres(conn)` /
`TaxStore.postgres_dsn(dsn)` لـ PostgreSQL (أي درايفر DB-API؛
`pip install "psycopg[binary]"`). التطبيق يُنشئ تلقائياً مجموعة MVP
(`POSTGRES_SCHEMA` في `store.py`)؛ أما الملف الكامل `db/schema.postgres.sql`
فهو نموذج الإنتاج الذي يزوّد التطبيقُ الأعلى مستوى فيه `company_id` بقية الحقول.

## قرارات تصميمية
1. **المبالغ كـ `Decimal` نصي (TEXT) في SQLite:** لا نوع عشري أصلي في
   SQLite، والتخزين كـ REAL/float يورّث أخطاء تقريب غير مقبولة ضريبياً.
   في PostgreSQL الإنتاجي يُفضَّل `NUMERIC(15,2)`.
2. **لقطة الإقرار (`tax_return_lines`):** الفواتير بيانات تشغيلية قابلة
   للتصحيح، والإقرار المُقدَّم حقيقة تاريخية — اللقطة تمنع التلاعب/الانحراف الصامت.
3. **التكرار يُكشف في طبقة المحرك لا بقيد فريد صارم وحده:** نفس رقم الفاتورة
   من موردين مختلفين مشروع؛ التكرار = (اتجاه + رقم + طرف) ويُستبعد من المجاميع مع رفع خطأ.
4. **لا عمود/قيمة لـ «API تقديم الإقرار»:** غياب مقصود على مستوى القاعدة
   والكود معاً، لأن القناة غير معلنة رسمياً وتتطلب تنسيقاً مع ZATCA.
5. **بيانات المكلّف حساسة:** الجداول أعلاه تُبنى على قاعدة خاصة بالمنشأة،
   ولا تُرفع ملفات `data/` أو `*.db` أو `.env` إلى المستودع العام
   (مغطاة في `.gitignore`).
