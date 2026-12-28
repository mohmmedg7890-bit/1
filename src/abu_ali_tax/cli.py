"""Command-line entry point.

Examples:
    python -m abu_ali_tax validate-vat 310055501200003
    PYTHONPATH=src python -m abu_ali_tax calculate \
        --sales examples/sales.csv --purchases examples/purchases.csv \
        --period-start 2026-10-01 --period-end 2026-10-31 \
        --report out/report.md --json out/result.json --csv-lines out/lines.csv
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from .adapters import AdapterConfigError, AdapterRequestError, create_erp_adapter
from .engine import calculate_tax_period
from .ingest import load_invoices_csv, load_invoices_json
from .models import Direction
from .report import render_markdown_report, write_csv_lines, write_json_report
from .validation import validate_sa_vat_number


def _parse_day(text: str) -> date:
    return date.fromisoformat(text)


def _cmd_validate_vat(args) -> int:
    result = validate_sa_vat_number(args.number)
    print(f"valid (format-only, BR-KSA-40): {result.valid}")
    print(f"normalized: {result.normalized}")
    for err in result.errors:
        print(f"error: {err}")
    if result.valid:
        print("Note: format check only — confirm registration on the ZATCA taxpayer lookup.")
    return 0 if result.valid else 2


def _cmd_calculate(args) -> int:
    invoices = []
    for path in args.sales or []:
        invoices += load_invoices_csv(path, default_direction=Direction.SALES)
    for path in args.purchases or []:
        invoices += load_invoices_csv(path, default_direction=Direction.PURCHASES)
    for path in args.invoices or []:
        invoices += load_invoices_json(path)
    if not invoices:
        print("No invoices loaded: pass --sales/--purchases CSV or --invoices JSON (see fetch-erp).",
              file=sys.stderr)
        return 2

    calc = calculate_tax_period(invoices, args.period_start, args.period_end)
    report = render_markdown_report(calc, company_name=args.company)
    if args.report:
        out = Path(args.report)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
        print(f"Report written: {out}")
    else:
        print(report)
    if args.json:
        print(f"JSON written: {write_json_report(args.json, calc, invoices)}")
    if args.csv_lines:
        print(f"CSV lines written: {write_csv_lines(args.csv_lines, invoices)}")
    print(f"net_vat_due={calc.net_vat_due} errors={len(calc.errors)} warnings={len(calc.warnings)}")
    return 1 if calc.errors else 0


def _cmd_fetch_erp(args) -> int:
    """Phase 1 via a live adapter: ERP → normalized invoices JSON.

    Feed the output straight into `calculate --invoices <file>`.
    Credentials come from the environment (see docs/ERP_ADAPTERS.md);
    for custom field mappings (SAP/generic) use the Python API instead.
    """
    try:
        adapter = create_erp_adapter(args.erp)
        invoices = adapter.fetch_invoices(args.period_start, args.period_end)
    except (AdapterConfigError, AdapterRequestError, ValueError) as exc:
        print(f"fetch-erp failed: {exc}", file=sys.stderr)
        return 2
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {"invoices": [inv.to_dict() for inv in invoices]}
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Fetched {len(invoices)} invoice(s) from {args.erp} → {out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="abu-ali-tax",
                                     description="Abu Ali AI — VAT tax-cycle helper (calculation + review report)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate-vat", help="Validate a Saudi VAT number format (15 digits, 3...3)")
    p_val.add_argument("number")
    p_val.set_defaults(func=_cmd_validate_vat)

    p_fetch = sub.add_parser("fetch-erp", help="Fetch period invoices from a live ERP (env credentials)")
    p_fetch.add_argument("--erp", required=True,
                         help="quickbooks | odoo | sap | rest (generic)")
    p_fetch.add_argument("--period-start", type=_parse_day, required=True)
    p_fetch.add_argument("--period-end", type=_parse_day, required=True)
    p_fetch.add_argument("--out", required=True, help="Normalized invoices JSON output path")
    p_fetch.set_defaults(func=_cmd_fetch_erp)

    p_calc = sub.add_parser("calculate", help="Calculate a VAT period from sales/purchase CSVs or fetched JSON")
    p_calc.add_argument("--sales", action="append", help="Sales CSV (repeatable)")
    p_calc.add_argument("--purchases", action="append", help="Purchases CSV (repeatable)")
    p_calc.add_argument("--invoices", action="append",
                        help="Invoices JSON from fetch-erp (repeatable)")
    p_calc.add_argument("--period-start", type=_parse_day, required=True)
    p_calc.add_argument("--period-end", type=_parse_day, required=True)
    p_calc.add_argument("--company", default="")
    p_calc.add_argument("--report", help="Markdown report output path (default: stdout)")
    p_calc.add_argument("--json", help="JSON output path")
    p_calc.add_argument("--csv-lines", help="Per-invoice CSV output path")
    p_calc.set_defaults(func=_cmd_calculate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
