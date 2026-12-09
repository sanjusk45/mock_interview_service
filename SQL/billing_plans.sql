CREATE TABLE IF NOT EXISTS billing_plans (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(50)  NOT NULL UNIQUE,  -- Starter | Growth | Enterprise
    price       NUMERIC(10,2),                  -- NULL for Enterprise (custom)
    per         VARCHAR(100) NOT NULL,          -- "college / month"
    features    JSONB        NOT NULL DEFAULT '[]',
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Auto-update triggers
CREATE TRIGGER trg_billing_plans_updated_at
    BEFORE UPDATE ON billing_plans
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE billing_plans
ADD COLUMN created_by INTEGER
REFERENCES super_admin(id)
ON DELETE SET NULL;



-- ============================================================================
-- SEED: Default plans
-- ============================================================================
INSERT INTO billing_plans (name, price, per, features) VALUES
('Starter',    500.00, 'college / month',
 '["Up to 200 students", "3 domains", "Basic analytics"]'),
('Growth',     900.00, 'college / month',
 '["Up to 600 students", "8 domains", "Advanced analytics", "Priority support"]'),
('Enterprise', NULL,   'contact us',
 '["Unlimited students", "All domains", "Dedicated support", "SLA guarantee"]')
ON CONFLICT DO NOTHING;

ALTER TABLE billing_plans
    ADD COLUMN IF NOT EXISTS created_by INTEGER,
    ADD COLUMN IF NOT EXISTS modified_by INTEGER;
