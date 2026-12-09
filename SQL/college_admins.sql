CREATE TABLE college_admins (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    college_id        UUID NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,

    first_name        VARCHAR(100) NOT NULL,
    last_name         VARCHAR(100) NOT NULL,
    email             VARCHAR(255) NOT NULL UNIQUE,
    password_hash     TEXT NOT NULL,
    phone             VARCHAR(20),
    role              VARCHAR(50) NOT NULL DEFAULT 'COLLEGE_ADMIN',
    is_active         BOOLEAN NOT NULL DEFAULT TRUE,
    fcm_token         TEXT,

    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_college_admins_college_id ON college_admins(college_id);

CREATE TRIGGER trg_college_admins_updated_at
BEFORE UPDATE ON college_admins
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();