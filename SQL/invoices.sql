CREATE TABLE IF NOT EXISTS invoices (
    id              SERIAL PRIMARY KEY,
    invoice_number  VARCHAR(30)   NOT NULL UNIQUE,  -- INV-2026-001
    college_id      UUID          REFERENCES colleges(id) ON DELETE SET NULL,
    plan_id         INTEGER       REFERENCES billing_plans(id) ON DELETE SET NULL,
    colleges_count  INTEGER       NOT NULL DEFAULT 0,  -- how many colleges billed
    amount          NUMERIC(12,2) NOT NULL,
    currency        VARCHAR(5)    NOT NULL DEFAULT 'INR',
    status          VARCHAR(20)   NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Paid', 'Overdue', 'Cancelled')),
    period_start    DATE          NOT NULL,
    period_end      DATE          NOT NULL,
    due_date        DATE          NOT NULL,
    paid_at         TIMESTAMPTZ,
    notes           TEXT,
    created_at      TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE INDEX idx_invoices_college_id ON invoices(college_id);
CREATE INDEX idx_invoices_status     ON invoices(status);
CREATE INDEX idx_invoices_period     ON invoices(period_start, period_end);

CREATE TRIGGER trg_invoices_updated_at
    BEFORE UPDATE ON invoices
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
	
ALTER TABLE invoices
ADD COLUMN created_by INTEGER
REFERENCES super_admin(id)
ON DELETE SET NULL;

ALTER TABLE invoices
    ADD COLUMN IF NOT EXISTS created_by INTEGER,
    ADD COLUMN IF NOT EXISTS modified_by INTEGER;
