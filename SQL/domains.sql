CREATE TABLE domains (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    college_id        UUID NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
 
    name              VARCHAR(255) NOT NULL,
    status            VARCHAR(20) NOT NULL DEFAULT 'Active'
                      CHECK (status IN ('Active', 'Inactive')),
 
    -- Denormalized counts shown on the domain cards (topics, questions).
    -- Same tradeoff as colleges.students_count: simple to read, must be
    -- kept in sync by the app (or via triggers once topics/questions exist).
    topics_count      INTEGER NOT NULL DEFAULT 0,
    questions_count   INTEGER NOT NULL DEFAULT 0,
 
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
 
    -- A college shouldn't enable the same domain name twice
    CONSTRAINT uq_domains_college_name UNIQUE (college_id, name)
);
 
CREATE INDEX idx_domains_college_id ON domains(college_id);
CREATE INDEX idx_domains_status ON domains(status);
 
CREATE TRIGGER trg_domains_updated_at
BEFORE UPDATE ON domains
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();
select * from domains;