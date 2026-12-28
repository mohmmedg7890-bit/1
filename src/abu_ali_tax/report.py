"""Phase 3 — report preparation (تجهيز الإقرار والتقرير للمدير المالي).

Produces the executive summary, detailed VAT table, supporting-document
list and risk findings, as Markdown (human-readable, Arabic), JSON
(machine-readable) and CSV (per-invoice lines for the reviewer).
"""

from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path

from .engine import TaxCalculation
from .models import CLASSIFICATION_LABELS_AR, Invoice, Severity, money


def format_sar(amount: Decimal) -> str:
    return f"{money(amount):,.2f} ر.س"


def render_markdown_report(calc: TaxCalculation, company_name: str = "",
                           workflow_status: str = "draft") -> str:
    due = calc.net_vat_due
    if due > 0:
        due_text = f"**{format_sar(due)}** مستحقة الدفع لهيئة الزكاة والضريبة والجمارك (ZATCA)"
    elif due < 0:
        due_text = f"**{format_sar(-due)}** رصيد دائن يُرحَّل للفترة التالية (ضريبة مدخلات > مخرجات)"
    else:
        due_text = "**0.00 ر.س** — لا يوجد مستحق عن هذه الفترة"

    lines = [
        f"# تقرير ضريبة القيمة المضافة — Abu Ali AI",
        "",
        f"- **المنشأة:** {company_name or '—'}",
        f"- **الفترة الضريبية:** {calc.period_start.isoformat()} إلى {calc.period_end.isoformat()}",
        f"- **حالة الإقرار:** {workflow_status} (يتطلب مراجعة المدير المالي قبل التقديم)",
        f"- **المستندات المشمولة:** {len(calc.included_invoice_numbers)} "
        f"(مستبعدة لخارج الفترة: {calc.excluded_out_of_period}، مكررة: {calc.excluded_duplicates})",
        "",
        "## الملخص التنفيذي",
        "",
        f"صافي الضريبة المستحقة = ضريبة المخرجات − ضريبة المدخلات القابلة للخصم "
        f"= {format_sar(calc.output_vat)} − {format_sar(calc.deductible_input_vat)} = {due_text}.",
        "",
        "## جدول الضريبة بالتفصيل",
        "",
        "| البند | صافي المبلغ (قبل الضريبة) | الضريبة |",
        "|---|---|---|",
        f"| مبيعات خاضعة (15%) | {format_sar(calc.sales_net_taxable)} | {format_sar(calc.sales_vat_taxable)} |",
        f"| مبيعات خاضعة بنسبة صفر (تصدير…) | {format_sar(calc.sales_net_zero_rated)} | {format_sar(calc.sales_vat_zero_rated)} |",
        f"| مبيعات معفاة | {format_sar(calc.sales_net_exempt)} | — |",
        f"| **إجمالي ضريبة المخرجات** | | **{format_sar(calc.output_vat)}** |",
        f"| مشتريات قابلة لخصم الضريبة | {format_sar(calc.purchases_net_deductible)} | {format_sar(calc.purchases_vat_deductible)} |",
        f"| مشتريات غير قابلة للخصم (معفاة / بدون رقم ضريبي صحيح) | {format_sar(calc.purchases_net_non_deductible)} | {format_sar(calc.purchases_vat_non_deductible)} (غير محسومة) |",
        f"| **صافي الضريبة المستحقة** | | **{format_sar(due)}** |",
        "",
    ]

    errors = calc.errors
    warnings = calc.warnings
    lines += ["## المخاطر والملاحظات (نتائج التدقيق)", ""]
    if not calc.findings:
        lines.append("✅ لا توجد ملاحظات — اجتازت المستندات جميع فحوصات المحرك.")
    else:
        if errors:
            lines.append(f"### 🔴 أخطاء تمنع الاعتماد ({len(errors)})")
            lines += [f"- **[{f.code}]** فاتورة `{f.invoice_number}`: {f.message}" if f.invoice_number
                      else f"- **[{f.code}]** {f.message}" for f in errors]
            lines.append("")
        if warnings:
            lines.append(f"### ⚠️ تنبيهات للمراجعة ({len(warnings)})")
            lines += [f"- **[{f.code}]** فاتورة `{f.invoice_number}`: {f.message}" if f.invoice_number
                      else f"- **[{f.code}]** {f.message}" for f in warnings]
            lines.append("")

    lines += [
        "## خطوات التقديم التالية (يدوية عبر البوابة)",
        "",
        "1. مراجعة المدير المالي / المحاسب المعتمد للأرقام أعلاه واعتمادها.",
        "2. تسجيل الدخول لبوابة ZATCA بحساب المنشأة عبر النفاذ الوطني (Nafath).",
        "3. تعبئة الإقرار الضريبي يدوياً في البوابة (لا يوجد API عام معلن لتقديم الإقرار).",
        "4. سداد المستحق إلكترونياً، وحفظ إشعار الاستلام وأرشفته في النظام.",
        "",
        "> ⚠️ هذا التقرير مُجهَّز آلياً للمراجعة البشرية ولا يُقدَّم تلقائياً إلى ZATCA.",
        "",
    ]
    return "\n".join(lines)


def write_json_report(path: str | Path, calc: TaxCalculation,
                      invoices: list[Invoice] | None = None) -> Path:
    payload = calc.to_dict()
    if invoices is not None:
        payload["invoices"] = [i.to_dict() for i in invoices]
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def write_csv_lines(path: str | Path, invoices: list[Invoice]) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = ["invoice_number", "direction", "doc_type", "date", "counterparty_name",
              "counterparty_vat_number", "classification", "net_amount", "vat_amount",
              "total_amount", "signed_net", "signed_vat", "signed_total", "fatoora_uuid"]
    with out.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for inv in invoices:
            row = inv.to_dict()
            writer.writerow({k: row.get(k, "") for k in fields})
    return out
