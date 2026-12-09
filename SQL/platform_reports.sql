CREATE TABLE IF NOT EXISTS platform_reports (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(255)  NOT NULL,
    type                VARCHAR(20)   NOT NULL,   -- Usage | Summary | Billing | Analytics
    format              VARCHAR(10)   NOT NULL DEFAULT 'csv',
    status              VARCHAR(20)   NOT NULL DEFAULT 'Ready',  -- Ready | Generating | Failed
    storage_key         VARCHAR(255),              -- relative path under app/uploads, NULL until Ready
    file_size_bytes     INTEGER       NOT NULL DEFAULT 0,
    params              JSONB         NOT NULL DEFAULT '{}',     -- filters used to generate (period, college_id, etc.)
    generated_by        INTEGER       REFERENCES super_admin(id) ON DELETE SET NULL,
    error_message       TEXT,
    created_at          TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ   NOT NULL DEFAULT now()
);
 
CREATE INDEX IF NOT EXISTS idx_platform_reports_type ON platform_reports(type);
CREATE INDEX IF NOT EXISTS idx_platform_reports_created_at ON platform_reports(created_at DESC);
 
ALTER TABLE platform_reports
ADD CONSTRAINT platform_reports_type_check
CHECK (type IN ('Usage', 'Summary', 'Billing', 'Analytics'));
 
ALTER TABLE platform_reports
ADD CONSTRAINT platform_reports_status_check
CHECK (status IN ('Ready', 'Generating', 'Failed'));
 
-- Auto-update trigger (reuses the set_updated_at() function already defined
-- for billing_plans — do not redefine it if it already exists in your DB)
CREATE TRIGGER trg_platform_reports_updated_at
    BEFORE UPDATE ON platform_reports
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();