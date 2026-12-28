-- Abu Ali AI — VAT tax-cycle database model (نموذج قاعدة البيانات)
-- Dialect: SQLite-compatible DDL (portable to PostgreSQL with minor type
-- changes: TEXT dates -> DATE, TEXT amounts -> NUMERIC(15,2) recommended
-- in production; this MVP keeps amounts as TEXT to preserve exact Decimal
-- strings from the Python engine and avoid float rounding).
-- The Python TaxStore (src/abu_ali_tax/store.py) implements the MVP subset:
-- invoices, tax_returns, tax_return_lines, reviews, risk_findings,
-- bank_transactions, invoice_bank_matches, audit_log.

PRAGMA foreign_keys = ON;

-- The taxpayer (المنشأة المكلّفة)
CREATE TABLE companies (
    id              INTEGER PRIMARY KEY,
    legal_name      TEXT NOT NULL,
    vat_number      TEXT NOT NULL UNIQUE
                    CHECK (length(vat_number) = 15 AND vat_number GLOB '[0-9]*'
                           AND substr(vat_number,1,1) = '3' AND substr(vat_number,15,1) = '3'),
    cr_number       TEXT,
    vat_filing_frequency TEXT NOT NULL DEFAULT 'monthly'
                    CHECK (vat_filing_frequency IN ('monthly','quarterly')),
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Customers / suppliers (العملاء والموردون)
CREATE TABLE counterparties (
    id              INTEGER PRIMARY KEY,
    company_id      INTEGER NOT NULL REFERENCES companies(id),
    kind            TEXT NOT NULL CHECK (kind IN ('customer','supplier')),
    name            TEXT NOT NULL,
    vat_number      TEXT,            -- NULL allowed (B2C customers); format checked in app + ZATCA lookup
    cr_number       TEXT,
    UNIQUE (company_id, kind, name)
);

-- Classification rules driven by the accounting system's tax codes
CREATE TABLE tax_categories (
    id              INTEGER PRIMARY KEY,
    tax_code        TEXT NOT NULL UNIQUE,          -- e.g. STD15, EXP0, EXEMPT_FIN
    classification  TEXT NOT NULL CHECK (classification IN ('taxable','exempt','zero_rated')),
    vat_rate        TEXT NOT NULL DEFAULT '0.15',  -- decimal string
    description_ar  TEXT NOT NULL DEFAULT ''
);

-- Sales & purchase documents (فواتير المبيعات والمشتريات + إشعارات دائن/مدين)
CREATE TABLE invoices (
    id                      INTEGER PRIMARY KEY,
    company_id              INTEGER NOT NULL REFERENCES companies(id),
    counterparty_id         INTEGER REFERENCES counterparties(id),
    direction               TEXT NOT NULL CHECK (direction IN ('sales','purchases')),
    doc_type                TEXT NOT NULL DEFAULT 'invoice'
                            CHECK (doc_type IN ('invoice','credit_note','debit_note')),
    invoice_number          TEXT NOT NULL,
    invoice_date            TEXT NOT NULL,          -- ISO date YYYY-MM-DD
    net_amount              TEXT NOT NULL,          -- >= 0, before VAT
    vat_amount              TEXT NOT NULL DEFAULT '0',
    total_amount            TEXT NOT NULL,          -- = net + vat (app-enforced, see engine)
    tax_code                TEXT REFERENCES tax_categories(tax_code),
    classification          TEXT NOT NULL CHECK (classification IN ('taxable','exempt','zero_rated')),
    currency                TEXT NOT NULL DEFAULT 'SAR',
    fatoora_uuid            TEXT UNIQUE,            -- ZATCA FATOORA UUID (Phase 2), when cleared/reported
    fatoora_clearance_status TEXT NOT NULL DEFAULT 'unknown'
                            CHECK (fatoora_clearance_status IN ('unknown','cleared','reported','rejected')),
    source                  TEXT NOT NULL DEFAULT 'csv',  -- csv | json | erp_api | fatoora
    created_at              TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX idx_invoices_period ON invoices(company_id, invoice_date, direction);
CREATE INDEX idx_invoices_dup    ON invoices(direction, invoice_number, counterparty_id);
CREATE INDEX idx_invoices_fatoora ON invoices(fatoora_uuid);

-- Bank statements & reconciliation (كشوف البنك والمطابقة)
CREATE TABLE bank_transactions (
    id              INTEGER PRIMARY KEY,
    company_id      INTEGER NOT NULL REFERENCES companies(id),
    txn_date        TEXT NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    amount          TEXT NOT NULL,        -- signed: + in / - out
    reference       TEXT,
    balance_after   TEXT
);
CREATE TABLE invoice_bank_matches (
    id                  INTEGER PRIMARY KEY,
    invoice_id          INTEGER NOT NULL REFERENCES invoices(id),
    bank_transaction_id INTEGER NOT NULL REFERENCES bank_transactions(id),
    matched_by          TEXT NOT NULL,    -- human confirmer (no silent auto-match)
    note                TEXT NOT NULL DEFAULT '',
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (invoice_id, bank_transaction_id)
);

-- VAT periods & returns (الفترات والإقرارات)
CREATE TABLE tax_periods (
    id              INTEGER PRIMARY KEY,
    company_id      INTEGER NOT NULL REFERENCES companies(id),
    period_start    TEXT NOT NULL,
    period_end      TEXT NOT NULL,
    filing_due_date TEXT,                 -- computed per ZATCA rules; verify before relying on it
    UNIQUE (company_id, period_start, period_end)
);
CREATE TABLE tax_returns (
    id                  INTEGER PRIMARY KEY,
    company_id          INTEGER NOT NULL REFERENCES companies(id),
    tax_period_id       INTEGER NOT NULL REFERENCES tax_periods(id),
    status              TEXT NOT NULL DEFAULT 'draft'
                        CHECK (status IN ('draft','pending_review','approved','rejected','filed','archived')),
    output_vat          TEXT NOT NULL,
    deductible_input_vat TEXT NOT NULL,
    net_vat_due         TEXT NOT NULL,    -- >0 payable; <0 credit carried forward
    filing_channel      TEXT NOT NULL DEFAULT 'manual_portal'
                        CHECK (filing_channel IN ('manual_portal','manual_mobile_app')),
                        -- NOTE: no zatca_tax_return_api value by design (not officially announced)
    filing_reference    TEXT,             -- ZATCA portal submission reference
    receipt_reference   TEXT,             -- إشعار الاستلام
    filed_by            TEXT,
    filed_at            TEXT,
    created_at          TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Snapshot lines frozen at calculation time (so later invoice edits can't
-- silently change a filed return)
CREATE TABLE tax_return_lines (
    id              INTEGER PRIMARY KEY,
    tax_return_id   INTEGER NOT NULL REFERENCES tax_returns(id),
    line_code       TEXT NOT NULL,        -- sales_taxable, sales_zero_rated, sales_exempt,
                                          -- purchases_deductible, purchases_non_deductible
    net_amount      TEXT NOT NULL,
    vat_amount      TEXT NOT NULL
);

-- Human review gate (مراجعة واعتماد المدير المالي)
CREATE TABLE reviews (
    id              INTEGER PRIMARY KEY,
    tax_return_id   INTEGER NOT NULL REFERENCES tax_returns(id),
    actor           TEXT NOT NULL,
    action          TEXT NOT NULL,        -- submit_for_review | approve | reject | revise | mark_filed | archive
    comment         TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Engine findings (المخاطر والملاحظات)
CREATE TABLE risk_findings (
    id              INTEGER PRIMARY KEY,
    tax_return_id   INTEGER REFERENCES tax_returns(id),
    invoice_id      INTEGER REFERENCES invoices(id),
    code            TEXT NOT NULL,        -- DUPLICATE_INVOICE, INVALID_VAT_NUMBER, AMOUNT_MISMATCH, ...
    severity        TEXT NOT NULL CHECK (severity IN ('error','warning')),
    message         TEXT NOT NULL,
    resolved        INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Supporting documents (المرفقات: إشعارات، كشوف بنك، ملفات الفواتير)
CREATE TABLE attachments (
    id              INTEGER PRIMARY KEY,
    entity_type     TEXT NOT NULL,        -- invoice | tax_return | bank_statement
    entity_id       INTEGER NOT NULL,
    file_name       TEXT NOT NULL,
    storage_uri     TEXT NOT NULL,        -- object storage path; never store secrets here
    sha256          TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Immutable append-only audit trail (سجل التدقيق) — never UPDATE/DELETE rows
CREATE TABLE audit_log (
    id              INTEGER PRIMARY KEY,
    action          TEXT NOT NULL,
    entity_type     TEXT NOT NULL,
    entity_id       INTEGER,
    actor           TEXT NOT NULL DEFAULT 'system',
    details         TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX idx_audit_entity ON audit_log(entity_type, entity_id, created_at);
