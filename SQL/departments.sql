CREATE TABLE departments (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    college_id        UUID NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
    name              VARCHAR(255) NOT NULL,
    code              VARCHAR(50),
 
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
 
    -- Department names should be unique within a college (e.g. only one "CSE" per college)
    CONSTRAINT uq_departments_college_name UNIQUE (college_id, name)
);
 
CREATE INDEX idx_departments_college_id ON departments(college_id);
 
CREATE TRIGGER trg_departments_updated_at
BEFORE UPDATE ON departments
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

SELECT * FROM departments;