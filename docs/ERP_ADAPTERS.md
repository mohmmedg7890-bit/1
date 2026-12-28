# محولات ERP الحية (Live ERP Adapters)

كل المحولات في `src/abu_ali_tax/adapters/` — **stdlib فقط** (لا SDK تبعيات)،
نقل HTTPS قابل للحقن (`HttpTransport`) للاختبار دون شبكة، وبيانات اعتماد
من متغيرات البيئة حصراً. المبدأ الحاكم: **غياب الاعتماد أو فشل الطلب خطأ
صريح لا نتيجة فارغة** — فاتورة «صفر» كاذبة أخطر من رسالة خطأ.

```python
from abu_ali_tax.adapters import create_erp_adapter
from abu_ali_tax.ingest import ErpApiSource

adapter = create_erp_adapter("odoo")                      # من البيئة
invoices = adapter.fetch_invoices(start, end)             # list[Invoice]
# أو عبر واجهة المصدر الموحدة:
source = ErpApiSource("quickbooks")
invoices = source.fetch_invoices(start, end)
```

من سطر الأوامر (ثم الاحتساب من JSON الناتج):
```bash
abu-ali-tax fetch-erp --erp odoo \
  --period-start 2026-10-01 --period-end 2026-10-31 --out fetched.json
abu-ali-tax calculate --invoices fetched.json \
  --period-start 2026-10-01 --period-end 2026-10-31 --report out/report.md
```
(التخصيص العميق للخرائط الحقلية يتم عبر Python API فقط — انظر أدناه.)

---

## QuickBooks Online — `adapters/quickbooks.py`
| متغير البيئة | مطلوب | ملاحظة |
|---|---|---|
| `ABU_ALI_QBO_ACCESS_TOKEN` | ✅ | OAuth2 access token (صلاحيات قراءة شركة) — قصير العمر، يُجدَّد من تطبيق Intuit |
| `ABU_ALI_QBO_REALM_ID` | ✅ | معرّف الشركة من مطور Intuit |
| `ABU_ALI_QBO_BASE_URL` | اختياري | افتراضي إنتاج Intuit؛ غيّره لـ sandbox host للاختبار |

- الاستعلام عبر Query API v3 (`Invoice`, `CreditMemo`, `Bill`, `VendorCredit`)
  بفلتر `TxnDate` للفترة. الإجمالي `TotalAmt`؛ الضريبة من `TxnTaxDetail.TotalTax` والصافي مشتق (`total − tax`) عند توفر تفاصيل الضريبة (تختلف إعدادات الضريبة الحصرية/الشاملة بين الشركات).
- **الرقم الضريبي السعودي ليس حقل QBO قياسياً**: يُلتقط فقط إن عرضه
  المستأجر بمفتاح شبيه بـ VAT؛ وإلا `None` وتسري قواعد المحرك المتحفظة.
- التصنيف: ضريبة > 0 ⇒ خاضعة (`STD15`)؛ صفر ⇒ معفاة افتراضياً. للتمييز بين
  معفاة وصفرية (تصدير) مرّر `classification_by_tax_code={"<TaxCodeRef.value>": Classification.ZERO_RATED}`.
- تحقق أولي إلزامي على شركة QBO sandbox بنفس إعدادات الضريبة قبل الإنتاج.

## Odoo — `adapters/odoo.py`
| متغير البيئة | مطلوب | ملاحظة |
|---|---|---|
| `ABU_ALI_ODOO_BASE_URL` | ✅ | مثال `https://company.odoo.com` (بدون مسار) |
| `ABU_ALI_ODOO_DB` | ✅ | اسم قاعدة البيانات |
| `ABU_ALI_ODOO_USERNAME` | ✅ | مستخدم تكامل مخصص |
| `ABU_ALI_ODOO_PASSWORD` | ✅ | كلمة المرور أو **مفتاح API** للمستخدم (موصى به — من ملف المستخدم في Odoo) |

- JSON-RPC: `common.authenticate` (يُخزَّن الـ uid) ثم
  `search_read` على `account.move` بأنواع `out_invoice/out_refund/in_invoice/in_refund`
  ونطاق `invoice_date`، ثم `res.partner` للأرقام الضريبية، و`account.move.line`+`account.tax`
  اختيارياً للتصنيف (معفاة/صفرية بأسماء الضرائب) مع تدهور رشيد عند غيابه في الإصدارات الأقدم.
- **أمنياً**: أنشئ مستخدم تكامل بصلاحية قراءة فقط على المحاسبة (`account.move`/partners)
  ولا تستخدم حساب مدير. مفتاح API قابل للإلغاء مستقلاً عن كلمة مرور بشرية.
- اختلافات إصدارات Odoo (17/18) في الحقول ممكنة — تحقق على قاعدة staging بنفس الإصدار.

## SAP S/4HANA (OData) — `adapters/sap.py`
| متغير البيئة | مطلوب | ملاحظة |
|---|---|---|
| `ABU_ALI_SAP_BASE_URL` | ✅ | جذر خدمة فواتير البيع مثلاً `.../API_BILLING_DOCUMENT_SRV` |
| `ABU_ALI_SAP_PURCHASE_BASE_URL` | اختياري | جذر خدمة فواتير الموردين (`API_SUPPLIER_INVOICE_SRV`) إن اختلفت |
| `ABU_ALI_SAP_ACCESS_TOKEN` | أحد الخيارين | Bearer (يُفضَّل إن توفر) |
| `ABU_ALI_SAP_USERNAME` + `ABU_ALI_SAP_PASSWORD` | أحد الخيارين | Basic — مستخدم اتصال (communication user) للقراءة فقط |

- يتبع `@odata.nextLink` (بسقف `max_pages` قابل للضبط) ويتعرف على المستندات
  الدائنة من مبالغ سالبة أو أنواع شبيهة بـ credit/refund.
- **حدّ صريح**: أسماء حقول SAP تختلف بين الخدمات والإصدارات؛ لذا الخرائط
  قابلة للضبط بالكامل عبر `SapMapping` (مسارات منقطة ببدائل مرتبة) وافتراضياتنا
  تستهدف واجهات الفوترة/فواتير الموردين القياسية. **تحقق من حقول مستأجرك
  الفعلية** (`$metadata` أو حمولة API Business Hub) وعدّل الخريطة عند الحاجة —
  لا تفترض أن الافتراضي ينطبق على إصدارك. غياب كيان فواتير الموردين (404)
  على نفس الجذر يُحتمل ويُرجع المبيعات فقط؛ أما جذر مشتريات مُعرَّف فلا يفشل بصمت أبداً.

## REST عام (أي ERP آخر) — `adapters/generic.py`
| متغير البيئة | مطلوب | ملاحظة |
|---|---|---|
| `ABU_ALI_GENERIC_ERP_URL` | ✅ | نقطة نهاية المستندات؛ تدعم `{start}`/`{end}` |
| `ABU_ALI_GENERIC_ERP_TOKEN` | ✅* | Bearer افتراضياً؛ عدّل `auth_header`/`auth_scheme` في Python API إن اختلفت المصادقة |

مثال تخصيص Python:
```python
from abu_ali_tax.adapters import GenericRestAdapter
from abu_ali_tax.models import Direction

adapter = GenericRestAdapter(
    endpoint_url="https://erp.example.com/api/v2/documents?from={start}&to={end}",
    items_path="data.items", next_path="data.next", max_pages=20,
    mapping={"invoice_number": "doc_number", "date": "issued_at",
             "direction": "kind", "counterparty_name": "party.name"},
    direction_values={"SALES_OUT": Direction.SALES, "PUR_IN": Direction.PURCHASES},
)
```
الاتجاه غير المعروف يرفع خطأ صريحاً بدل التخمين — وسّع `direction_values`
أو حدد `default_direction` واعياً.

---

## أمان الاعتماد (ينطبق على الكل)
- الأسرار في البيئة/مخزن أسرار المنصة فقط؛ `.env` مستثنى من Git (`.gitignore`) و`.env.example` قوالب بلا قيم.
- صلاحية قراءة فقط، مستخدم تكامل مخصص لكل نظام، وتدوير دوري للمفاتيح/التوكنات.
- لا تُسجَّل الترويسات أو التوكنات في أي سجل؛ أخطاء HTTP تُعاد بمقتطفات محدودة.
- التزم بمبدأ أقل صلاحية: محولات الفواتير لا تحتاج صلاحية كتابة ولا صلاحية تقديم إقرار.

## التحقق قبل الإنتاج (Checklist)
1. شغّل كل محول ضد بيئة اختبارية (sandbox/staging) بنفس إصدار/إعدادات الإنتاج.
2. قارن مجاميع فترة معروفة يدوياً بتقرير النظام الأصلي (عدد مستندات، صافي، ضريبة).
3. تحقق من حالات خاصة موجودة عندك: إشعارات دائن، مستندات معفاة/صفرية، عملات متعددة، أرقام ضريبية مفقودة.
4. اختبر فشل الاعتماد (توكن منتهٍ) وتأكد أن الرسالة واضحة ولا توجد «فترة فارغة» صامتة.
5. سجّل إصدار ERP وتاريخ التحقق في ملاحظات تشغيل المنشأة.
