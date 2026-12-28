# المعمارية (Architecture)

## النمط
**Modular Monolith** على FastAPI + PostgreSQL، مع فصل صارم بين الوحدات:

- `core` — المال (Decimal)، الوقت، المعرفات، الأخطاء، التدقيق، العزل بين المستأجرين (RLS).
- `identity` — المصادقة، RBAC، MFA، الجلسات.
- `ai_engine` + `agents` (18 وكيلاً متخصصاً) — يعملون فوق أدوات حتمية فقط؛ لا يحسب الذكاء الاصطناعي الضريبة بنفسه.
- `governance` — سياسات، موافقات بمحتوى مجمّد (snapshot)، مفتاح إيقاف، إيصالات تنفيذ.
- `accounting` — دفتر أستاذ مزدوج: مصدر الحقيقة المالي الوحيد.
- `billing`, `taxation` (+ النواة `src/abu_ali_tax`) — الفواتير والضريبة.
- القطاعات: `hospitality`, `real_estate`, `tourism_accommodation`, `commercial`, `investment`, `people`, `procurement`.
- `documents`, `knowledge`, `analytics`, `reporting`.
- `integrations` — موصلات مستقلة (قنوات حجز، بنوك، دفع، بريد/واتساب/SMS)، `zatca` (FATOORA) منفصل عن `government` (قدرات حكومية مشروطة).
- `automation` — Celery + سياسة إعادة محاولة + صندوق رسائل ميتة.

## قواعد ملزمة (AGENTS.md)
1. مصدر مالي وحيد: الدفتر. 2. أموال Decimal فقط. 3. عزل مستأجرين (RLS).
4. لا نشر دون موافقة بشرية مجمّدة المحتوى. 5. لا قواعد ضريبية/رسوم مخترعة.
6. لا حالة «مُقدَّم» دون إيصال خارجي. 7. المتصفح المحلي تشخيصي افتراضياً.

انظر docs/ADR/ لقرارات المعمارية.

