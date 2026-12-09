CREATE TABLE IF NOT EXISTS college_subscriptions (
    id              SERIAL PRIMARY KEY,
    college_id      UUID        NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
    plan_id         INTEGER     NOT NULL REFERENCES billing_plans(id) ON DELETE RESTRICT,
    status          VARCHAR(20) NOT NULL DEFAULT 'Active'
        CHECK (status IN ('Active', 'Cancelled', 'Expired', 'Trial')),
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_college_subscription UNIQUE (college_id)  -- one active sub per college
);

CREATE INDEX idx_subscriptions_college_id ON college_subscriptions(college_id);
CREATE INDEX idx_subscriptions_plan_id    ON college_subscriptions(plan_id);
CREATE INDEX idx_subscriptions_status     ON college_subscriptions(status);

CREATE TRIGGER trg_college_subscriptions_updated_at
    BEFORE UPDATE ON college_subscriptions
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();


ALTER TABLE college_subscriptions
ADD COLUMN created_by INTEGER
REFERENCES super_admin(id)
ON DELETE SET NULL;

ALTER TABLE college_subscriptions
    ADD COLUMN IF NOT EXISTS created_by INTEGER,
    ADD COLUMN IF NOT EXISTS modified_by INTEGER;
