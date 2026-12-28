"""Offline tests for live ERP adapters using fake transports that replay
realistic vendor payloads (QuickBooks Query API, Odoo JSON-RPC,
SAP OData, generic REST). No network, no credentials needed."""

import base64
import os
import unittest
import urllib.parse
from datetime import date
from decimal import Decimal
from unittest import mock

from abu_ali_tax.adapters import (
    AdapterConfigError, AdapterRequestError, GenericRestAdapter, OdooAdapter,
    QuickBooksAdapter, SapODataAdapter, create_erp_adapter,
)
from abu_ali_tax.ingest import ErpApiSource

START, END = date(2026, 10, 1), date(2026, 10, 31)
VAT_A = "310055501200003"


# --------------------------------------------------------------------------
# QuickBooks
# --------------------------------------------------------------------------
class FakeQuickBooksTransport:
    def __init__(self):
        self.urls = []

    def request_json(self, method, url, headers=None, json_body=None):
        self.urls.append(url)
        self.headers = headers
        sql = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["query"][0]
        if "FROM Invoice" in sql:
            return 200, {"QueryResponse": {"Invoice": [{
                "Id": "101", "DocNumber": "INV-QB-1", "TxnDate": "2026-10-05",
                "TotalAmt": 115000, "TxnTaxDetail": {"TotalTax": 15000},
                "CustomerRef": {"value": "1", "name": "عميل كويك بوكس"},
                "Line": [{"Amount": 100000, "TaxCodeRef": {"value": "TAX15"}}]}]}}
        if "FROM CreditMemo" in sql:
            return 200, {"QueryResponse": {"CreditMemo": [{
                "Id": "102", "DocNumber": "CN-QB-1", "TxnDate": "2026-10-20",
                "TotalAmt": 5750, "TxnTaxDetail": {"TotalTax": 750},
                "CustomerRef": {"value": "1", "name": "عميل كويك بوكس"}}]}}
        if "FROM Bill" in sql:
            return 200, {"QueryResponse": {"Bill": [{
                "Id": "201", "DocNumber": "BILL-QB-1", "TxnDate": "2026-10-03",
                "TotalAmt": 92000, "TxnTaxDetail": {"TotalTax": 12000},
                "VendorRef": {"value": "9", "name": "مورد", "VATNumber": "330077703300003"}}]}}
        return 200, {"QueryResponse": {}}  # VendorCredit: empty


class TestQuickBooks(unittest.TestCase):
    def test_maps_invoice_credit_and_bill(self):
        fake = FakeQuickBooksTransport()
        adapter = QuickBooksAdapter(realm_id="realm-1", access_token="tok", transport=fake)
        invoices = adapter.fetch_invoices(START, END)
        self.assertEqual(len(invoices), 3)
        by_number = {i.invoice_number: i for i in invoices}
        sale = by_number["INV-QB-1"]
        self.assertEqual(sale.direction.value, "sales")
        self.assertEqual(sale.net_amount, Decimal("100000.00"))   # 115000 - 15000 tax
        self.assertEqual(sale.vat_amount, Decimal("15000.00"))
        self.assertEqual(by_number["CN-QB-1"].doc_type.value, "credit_note")
        bill = by_number["BILL-QB-1"]
        self.assertEqual(bill.direction.value, "purchases")
        self.assertEqual(bill.counterparty_vat_number, "330077703300003")
        # auth + realm + period filter went out on the wire
        self.assertEqual(fake.headers["Authorization"], "Bearer tok")
        self.assertIn("/v3/realm-1/query", fake.urls[0])
        self.assertIn("2026-10-01", urllib.parse.unquote(fake.urls[0]))

    def test_missing_credentials_raise(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(AdapterConfigError):
                create_erp_adapter("quickbooks")


# --------------------------------------------------------------------------
# Odoo (JSON-RPC)
# --------------------------------------------------------------------------
class FakeOdooTransport:
    def __init__(self, auth_ok=True):
        self.auth_ok = auth_ok
        self.calls = []

    def request_json(self, method, url, headers=None, json_body=None):
        params = json_body["params"]
        self.calls.append(params)
        if params["service"] == "common":
            return 200, {"result": 7 if self.auth_ok else False}
        args = params["args"]
        model, rpc_method = args[3], args[4]
        assert rpc_method == "search_read"
        if model == "account.move":
            return 200, {"result": [
                {"id": 11, "name": "INV-ODOO-1", "move_type": "out_invoice",
                 "invoice_date": "2026-10-05", "partner_id": [51, "عميل أودو"],
                 "amount_untaxed": 100000, "amount_tax": 15000, "amount_total": 115000,
                 "currency_id": [1, "SAR"]},
                {"id": 12, "name": "CN-ODOO-1", "move_type": "out_refund",
                 "invoice_date": "2026-10-20", "partner_id": [51, "عميل أودو"],
                 "amount_untaxed": 5000, "amount_tax": 750, "amount_total": 5750,
                 "currency_id": [1, "SAR"]},
                {"id": 13, "name": "PUR-ODOO-1", "move_type": "in_invoice",
                 "invoice_date": "2026-10-03", "partner_id": [52, "مورد أودو"],
                 "amount_untaxed": 80000, "amount_tax": 12000, "amount_total": 92000,
                 "currency_id": [1, "SAR"]}]}
        if model == "res.partner":
            return 200, {"result": [
                {"id": 51, "name": "عميل أودو", "vat": VAT_A},
                {"id": 52, "name": "مورد أودو", "vat": "330077703300003"}]}
        if model == "account.move.line":
            return 200, {"result": [
                {"move_id": [11, "INV-ODOO-1"], "tax_ids": [1]},
                {"move_id": [12, "CN-ODOO-1"], "tax_ids": [1]},
                {"move_id": [13, "PUR-ODOO-1"], "tax_ids": [1]}]}
        if model == "account.tax":
            return 200, {"result": [{"id": 1, "name": "VAT 15%", "amount": 15.0}]}
        return 200, {"result": []}


class TestOdoo(unittest.TestCase):
    def _adapter(self, transport):
        return OdooAdapter(base_url="https://odoo.example", db="prod",
                           username="integration@x.sa", password="api-key",
                           transport=transport)

    def test_maps_moves_partners_and_taxes(self):
        fake = FakeOdooTransport()
        invoices = self._adapter(fake).fetch_invoices(START, END)
        self.assertEqual(len(invoices), 3)
        by_number = {i.invoice_number: i for i in invoices}
        self.assertEqual(by_number["INV-ODOO-1"].counterparty_vat_number, VAT_A)
        self.assertEqual(by_number["INV-ODOO-1"].classification.value, "taxable")
        self.assertEqual(by_number["CN-ODOO-1"].doc_type.value, "credit_note")
        self.assertEqual(by_number["PUR-ODOO-1"].direction.value, "purchases")
        self.assertEqual(by_number["PUR-ODOO-1"].net_amount, Decimal("80000.00"))
        self.assertEqual(fake.calls[0]["method"], "authenticate")

    def test_auth_failure_raises_not_empty(self):
        with self.assertRaises(AdapterRequestError):
            self._adapter(FakeOdooTransport(auth_ok=False)).fetch_invoices(START, END)

    def test_missing_env_raises(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(AdapterConfigError):
                create_erp_adapter("odoo")


# --------------------------------------------------------------------------
# SAP OData
# --------------------------------------------------------------------------
class FakeSapTransport:
    def __init__(self, purchase_404=False, always_next=False):
        self.purchase_404 = purchase_404
        self.always_next = always_next
        self.billing_calls = 0
        self.headers_seen = []

    def request_json(self, method, url, headers=None, json_body=None):
        self.headers_seen.append(headers or {})
        if self.always_next:  # every page points to another page (cap test)
            return 200, {"value": [], "@odata.nextLink": "https://sap.example/next"}
        if "A_SupplierInvoice" in url:
            if self.purchase_404:
                raise AdapterRequestError("404", status=404, body="not found")
            return 200, {"value": [{
                "SupplierInvoice": "510001", "DocumentDate": "2026-10-03T00:00:00Z",
                "NetAmount": "80000", "TaxAmount": "12000", "GrossInvoiceAmount": "92000",
                "SupplierName": "مورد SAP", "SupplierVATNumber": "330077703300003"}]}
        if "A_BillingDocument" in url:
            self.billing_calls += 1
            if self.always_next:
                return 200, {"value": [], "@odata.nextLink": "https://sap.example/next"}
            if self.billing_calls == 1:
                return 200, {"value": [{
                    "BillingDocument": "800001", "BillingDocumentDate": "2026-10-05T00:00:00Z",
                    "BillingDocumentNetAmount": "100000", "TaxAmount": "15000",
                    "SoldToPartyName": "عميل SAP", "SoldToPartyVATNumber": VAT_A,
                    "BillingDocumentType": "F2"}],
                    "@odata.nextLink": "https://sap.example/srv/A_BillingDocument?page=2"}
            return 200, {"value": [{
                "BillingDocument": "800002", "BillingDocumentDate": "2026-10-20T00:00:00Z",
                "BillingDocumentNetAmount": "-5000", "TaxAmount": "-750",
                "SoldToPartyName": "عميل SAP", "BillingDocumentType": "G2"}]}
        return 200, {"value": []}


class TestSap(unittest.TestCase):
    def test_pagination_credit_and_purchases(self):
        fake = FakeSapTransport()
        adapter = SapODataAdapter(base_url="https://sap.example/srv",
                                  access_token="tok", transport=fake)
        invoices = adapter.fetch_invoices(START, END)
        self.assertEqual(len(invoices), 3)
        by_number = {i.invoice_number: i for i in invoices}
        self.assertEqual(by_number["800001"].vat_amount, Decimal("15000.00"))
        self.assertEqual(by_number["800001"].counterparty_vat_number, VAT_A)
        credit = by_number["800002"]
        self.assertEqual(credit.doc_type.value, "credit_note")
        self.assertEqual(credit.net_amount, Decimal("5000.00"))  # stored positive
        self.assertEqual(credit.signed_vat, Decimal("-750.00"))
        self.assertEqual(by_number["510001"].direction.value, "purchases")
        self.assertEqual(fake.billing_calls, 2)  # nextLink followed

    def test_basic_auth_header(self):
        fake = FakeSapTransport()
        adapter = SapODataAdapter(base_url="https://sap.example/srv",
                                  username="comm-user", password="s3cret", transport=fake)
        adapter.fetch_invoices(START, END)
        auth = fake.headers_seen[0]["Authorization"]
        self.assertTrue(auth.startswith("Basic "))
        self.assertEqual(base64.b64decode(auth[6:]).decode(), "comm-user:s3cret")

    def test_missing_purchase_entity_404_tolerated_without_separate_root(self):
        adapter = SapODataAdapter(base_url="https://sap.example/srv", access_token="tok",
                                  transport=FakeSapTransport(purchase_404=True))
        invoices = adapter.fetch_invoices(START, END)
        self.assertEqual({i.direction.value for i in invoices}, {"sales"})

    def test_pagination_cap_raises(self):
        adapter = SapODataAdapter(base_url="https://sap.example/srv", access_token="tok",
                                  transport=FakeSapTransport(always_next=True), max_pages=2)
        with self.assertRaises(AdapterConfigError):
            adapter.fetch_invoices(START, END)

    def test_missing_env_raises(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(AdapterConfigError):
                create_erp_adapter("sap")


# --------------------------------------------------------------------------
# Generic REST
# --------------------------------------------------------------------------
class FakeGenericTransport:
    def __init__(self):
        self.urls = []

    def request_json(self, method, url, headers=None, json_body=None):
        self.urls.append(url)
        if "page=2" in url:
            return 200, {"data": {"items": [{
                "doc_number": "G-3", "issued_at": "2026-10-09", "kind": "PUR_IN",
                "party_name": "مورد عام", "party_vat": "330077703300003",
                "net": "80000", "tax": "12000", "gross": "92000"}], "next": None}}
        return 200, {"data": {"items": [
            {"doc_number": "G-1", "issued_at": "2026-10-05", "kind": "SALES_OUT",
             "party_name": "عميل عام", "party_vat": VAT_A,
             "net": "100000", "tax": "15000", "gross": "115000", "type": "invoice"},
            {"doc_number": "G-2", "issued_at": "2026-10-20", "kind": "SALES_OUT",
             "party_name": "عميل عام", "party_vat": VAT_A,
             "net": "5000", "tax": "750", "gross": "5750", "type": "credit_note"}],
            "next": "https://erp.example/api/docs?page=2"}}


class TestGenericRest(unittest.TestCase):
    def _adapter(self, transport):
        return GenericRestAdapter(
            endpoint_url="https://erp.example/api/docs?from={start}&to={end}",
            access_token="tok", transport=transport, items_path="data.items",
            next_path="data.next", max_pages=5,
            mapping={"invoice_number": "doc_number", "date": "issued_at",
                     "direction": "kind", "doc_type": "type",
                     "counterparty_name": "party_name",
                     "counterparty_vat_number": "party_vat",
                     "net_amount": "net", "vat_amount": "tax", "total_amount": "gross"},
            direction_values={"sales_out": "sales", "pur_in": "purchases"},
            default_direction=None)

    def test_mapping_pagination_and_period_substitution(self):
        # direction_values values may be enums or plain strings; normalize:
        from abu_ali_tax.models import Direction
        adapter = self._adapter(FakeGenericTransport())
        adapter.direction_values = {"sales_out": Direction.SALES, "pur_in": Direction.PURCHASES}
        invoices = adapter.fetch_invoices(START, END)
        self.assertEqual([i.invoice_number for i in invoices], ["G-1", "G-2", "G-3"])
        self.assertEqual(invoices[1].doc_type.value, "credit_note")
        self.assertEqual(invoices[2].direction.value, "purchases")
        self.assertIn("from=2026-10-01", adapter.transport.urls[0])
        self.assertIn("page=2", adapter.transport.urls[1])

    def test_unknown_direction_raises(self):
        adapter = GenericRestAdapter(endpoint_url="https://erp.example/x", access_token="t",
                                     transport=FakeGenericTransport(), items_path="data.items")
        with self.assertRaises(AdapterConfigError):
            adapter.fetch_invoices(START, END)


class TestFactoryAndErpApiSource(unittest.TestCase):
    def test_unknown_erp_raises(self):
        with self.assertRaises(AdapterConfigError):
            create_erp_adapter("netsuite-unknown")

    def test_erp_api_source_delegates_with_overrides(self):
        fake = FakeQuickBooksTransport()
        source = ErpApiSource("quickbooks", transport=fake,
                              realm_id="realm-9", access_token="tok2")
        invoices = source.fetch_invoices(START, END)
        self.assertEqual(len(invoices), 3)
        self.assertIn("realm-9", fake.urls[0])


class TestCliFetchThenCalculate(unittest.TestCase):
    def test_fetch_erp_then_calculate_round_trip(self):
        import json as _json
        import tempfile
        from pathlib import Path as _Path

        from abu_ali_tax import cli
        from abu_ali_tax.models import Direction as _Dir
        from abu_ali_tax.models import Invoice as _Invoice

        fake_adapter = mock.Mock()
        fake_adapter.fetch_invoices.return_value = [_Invoice(
            invoice_number="CLI-1", direction=_Dir.SALES,
            invoice_date=date(2026, 10, 5), counterparty_name="عميل",
            counterparty_vat_number=VAT_A, net_amount=Decimal("100000"),
            vat_amount=Decimal("15000"), tax_code="STD15")]
        with tempfile.TemporaryDirectory() as tmp:
            fetched = _Path(tmp) / "fetched.json"
            result = _Path(tmp) / "result.json"
            with mock.patch.object(cli, "create_erp_adapter", return_value=fake_adapter):
                rc = cli.main(["fetch-erp", "--erp", "odoo",
                               "--period-start", "2026-10-01", "--period-end", "2026-10-31",
                               "--out", str(fetched)])
            self.assertEqual(rc, 0)
            self.assertEqual(_json.loads(fetched.read_text(encoding="utf-8"))["invoices"][0]["invoice_number"], "CLI-1")

            rc = cli.main(["calculate", "--invoices", str(fetched),
                           "--period-start", "2026-10-01", "--period-end", "2026-10-31",
                           "--json", str(result)])
            self.assertEqual(rc, 0)  # clean invoice: no findings
            payload = _json.loads(result.read_text(encoding="utf-8"))
            self.assertEqual(payload["net_vat_due"], "15000.00")

    def test_fetch_erp_config_error_exit_2(self):
        from abu_ali_tax import cli
        with mock.patch.object(cli, "create_erp_adapter",
                               side_effect=AdapterConfigError("missing ABU_ALI_X")):
            rc = cli.main(["fetch-erp", "--erp", "odoo",
                           "--period-start", "2026-10-01", "--period-end", "2026-10-31",
                           "--out", "/tmp/never.json"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
