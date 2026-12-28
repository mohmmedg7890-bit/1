-- Abu Ali AI — VAT tax-cycle database model, PostgreSQL 15+ (production)
-- نموذج قاعدة البيانات — نسخة PostgreSQL الإنتاجية
--
-- Apply:  psql "$ABU_ALI_POSTGRES_DSN" -v ON_ERROR_STOP=1 -f db/schema.postgres.sql
-- Or with Python: TaxStore.postgres_dsn(dsn) creates the MVP subset below
-- (same table names/types, without companies/attachments); this full file
-- is the production model where the app supplies company_id etc.
--
-- Production choices vs the SQLite MVP (db/schema.sql):
--   * Money is NUMERIC(15,2) (exact decimal arithmetic in the database).
--   * Dates are DATE, timestamps TIMESTAMPTZ.
--   * audit_log is append-only, enforced by trigger (defence in depth —
--     a superuser can still disable it; restrict UPDATE/DELETE grants too).

BEGIN;

CREATE TABLE IF NOT EXISTS companies (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    legal_name              TEXT NOT NULL,
    vat_number              TEXT NOT NULL UNIQUE
                            CHECK (vat_number ~ '^[0-9]{15}$'
                                   AND left(vat_number, 1) = '3'
                                   AND right(vat_number, 1) = '3'),
    cr_number               TEXT,
    vat_filing_frequency    TEXT NOT NULL DEFAULT 'monthly'
                            CHECK (vat_filing_frequency IN ('monthly', 'quarterly')),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS counterparties (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
    kind            TEXT NOT NULL CHECK (kind IN ('customer', 'supplier')),
    name            TEXT NOT NULL,
    vat_number      TEXT,  -- NULL allowed (B2C); format-only check, verify registration with ZATCA
    cr_number       TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (company_id, kind, name)
);

CREATE TABLE IF NOT EXISTS tax_categories (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tax_code        TEXT NOT NULL UNIQUE,
    classification  TEXT NOT NULL CHECK (classification IN ('taxable', 'exempt', 'zero_rated')),
    vat_rate        NUMERIC(7, 4) NOT NULL DEFAULT 0.15 CHECK (vat_rate >= 0 AND vat_rate <= 1),
    description_ar  TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS invoices (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id              BIGINT NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
    counterparty_id         BIGINT REFERENCES counterparties(id) ON DELETE RESTRICT,
    direction               TEXT NOT NULL CHECK (direction IN ('sales', 'purchases')),
    doc_type                TEXT NOT NULL DEFAULT 'invoice'
                            CHECK (doc_type IN ('invoice', 'credit_note', 'debit_note')),
    invoice_number          TEXT NOT NULL,
    invoice_date            DATE NOT NULL,
    net_amount              NUMERIC(15, 2) NOT NULL CHECK (net_amount >= 0),
    vat_amount              NUMERIC(15, 2) NOT NULL DEFAULT 0 CHECK (vat_amount >= 0),
    total_amount            NUMERIC(15, 2) NOT NULL CHECK (total_amount >= 0),
    tax_code                TEXT REFERENCES tax_categories(tax_code) ON DELETE RESTRICT,
    classification          TEXT NOT NULL CHECK (classification IN ('taxable', 'exempt', 'zero_rated')),
    currency                TEXT NOT NULL DEFAULT 'SAR',
    fatoora_uuid            TEXT UNIQUE,  -- ZATCA FATOORA UUID (Phase 2), when cleared/reported
    fatoora_clearance_status TEXT NOT NULL DEFAULT 'unknown'
                            CHECK (fatoora_clearance_status IN ('unknown', 'cleared', 'reported', 'rejected')),
    source                  TEXT NOT NULL DEFAULT 'csv',  -- csv | json | quickbooks | odoo | sap | generic_rest
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_invoices_period  ON invoices(company_id, invoice_date, direction);
CREATE INDEX IF NOT EXISTS idx_invoices_dup     ON invoices(direction, invoice_number, counterparty_id);
CREATE INDEX IF NOT EXISTS idx_invoices_fatoora ON invoices(fatoora_uuid) WHERE fatoora_uuid IS NOT NULL;

CREATE TABLE IF NOT EXISTS bank_transactions (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
    txn_date        DATE NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    amount          NUMERIC(15, 2) NOT NULL,  -- signed: + in / - out
    reference       TEXT,
    balance_after   NUMERIC(15, 2)
);

CREATE TABLE IF NOT EXISTS invoice_bank_matches (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    invoice_id          BIGINT NOT NULL REFERENCES invoices(id) ON DELETE RESTRICT,
    bank_transaction_id BIGINT NOT NULL REFERENCES bank_transactions(id) ON DELETE RESTRICT,
    matched_by          TEXT NOT NULL,  -- human confirmer (no silent auto-match)
    note                TEXT NOT NULL DEFAULT '',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (invoice_id, bank_transaction_id)
);

CREATE TABLE IF NOT EXISTS tax_periods (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
    period_start    DATE NOT NULL,
    period_end      DATE NOT NULL,
    filing_due_date DATE,
    UNIQUE (company_id, period_start, period_end),
    CHECK (period_end >= period_start)
);

CREATE TABLE IF NOT EXISTS tax_returns (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id          BIGINT NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
    tax_period_id       BIGINT NOT NULL REFERENCES tax_periods(id) ON DELETE RESTRICT,
    status              TEXT NOT NULL DEFAULT 'draft'
                        CHECK (status IN ('draft', 'pending_review', 'approved', 'rejected', 'filed', 'archived')),
    output_vat          NUMERIC(15, 2) NOT NULL,
    deductible_input_vat NUMERIC(15, 2) NOT NULL,
    net_vat_due         NUMERIC(15, 2) NOT NULL,  -- >0 payable; <0 credit carried forward
    filing_channel      TEXT NOT NULL DEFAULT 'manual_portal'
                        CHECK (filing_channel IN ('manual_portal', 'manual_mobile_app')),
                        -- No zatca_tax_return_api value by design (not officially announced)
    filing_reference    TEXT,
    receipt_reference   TEXT,  -- إشعار الاستلام
    filed_by            TEXT,
    filed_at            TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tax_return_lines (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tax_return_id   BIGINT NOT NULL REFERENCES tax_returns(id) ON DELETE RESTRICT,
    line_code       TEXT NOT NULL,
    net_amount      NUMERIC(15, 2) NOT NULL,
    vat_amount      NUMERIC(15, 2) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_return_lines ON tax_return_lines(tax_return_id, line_code);

CREATE TABLE IF NOT EXISTS reviews (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tax_return_id   BIGINT NOT NULL REFERENCES tax_returns(id) ON DELETE RESTRICT,
    actor           TEXT NOT NULL,
    action          TEXT NOT NULL,
    comment         TEXT NOT NULL DEFAULT '',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS risk_findings (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tax_return_id   BIGINT REFERENCES tax_returns(id) ON DELETE RESTRICT,
    invoice_id      BIGINT REFERENCES invoices(id) ON DELETE RESTRICT,
    code            TEXT NOT NULL,
    severity        TEXT NOT NULL CHECK (severity IN ('error', 'warning')),
    message         TEXT NOT NULL,
    resolved        BOOLEAN NOT NULL DEFAULT false,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_findings_return ON risk_findings(tax_return_id, severity);

CREATE TABLE IF NOT EXISTS attachments (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    entity_type     TEXT NOT NULL,
    entity_id       BIGINT NOT NULL,
    file_name       TEXT NOT NULL,
    storage_uri     TEXT NOT NULL,  -- object-storage path; never store secrets here
    sha256          TEXT CHECK (sha256 IS NULL OR sha256 ~ '^[0-9a-f]{64}$'),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_log (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    action          TEXT NOT NULL,
    entity_type     TEXT NOT NULL,
    entity_id       BIGINT,
    actor           TEXT NOT NULL DEFAULT 'system',
    details         TEXT NOT NULL DEFAULT '',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_log(entity_type, entity_id, created_at);

-- Append-only audit trail: block mutation at the database layer too.
CREATE OR REPLACE FUNCTION prevent_audit_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'audit_log is append-only (% cannot %)', TG_TABLE_NAME, TG_OP;
END;
$$;
DROP TRIGGER IF EXISTS trg_audit_no_update ON audit_log;
DROP TRIGGER IF EXISTS trg_audit_no_delete ON audit_log;
CREATE TRIGGER trg_audit_no_update BEFORE UPDATE ON audit_log
    FOR EACH ROW EXECUTE FUNCTION prevent_audit_mutation();
CREATE TRIGGER trg_audit_no_delete BEFORE DELETE ON audit_log
    FOR EACH ROW EXECUTE FUNCTION prevent_audit_mutation();

COMMENT ON TABLE companies          IS 'المنشأة المكلّفة';
COMMENT ON TABLE invoices           IS 'فواتير مبيعات/مشتريات وإشعارات دائن/مدين';
COMMENT ON TABLE tax_returns        IS 'إقرارات القيمة المضافة وحالات اعتمادها';
COMMENT ON TABLE tax_return_lines   IS 'لقطة مجمدة لسطور الإقرار وقت الاحتساب';
COMMENT ON TABLE reviews            IS 'قرارات المدير المالي البشرية';
COMMENT ON TABLE risk_findings      IS 'نتائج تدقيق المحرك (مخاطر وملاحظات)';
COMMENT ON TABLE audit_log          IS 'سجل تدقيق إلحاقي فقط — ممنوع التعديل والحذف';
COMMENT ON COLUMN tax_returns.filing_channel IS 'يدوي فقط عبر بوابة ZATCA؛ لا يوجد API عام معلن لتقديم الإقرار';

COMMIT;
