CREATE TABLE modules (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    college_id        UUID NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
 
    name              VARCHAR(255) NOT NULL,
    level             VARCHAR(20) NOT NULL DEFAULT 'Beginner'
                      CHECK (level IN ('Beginner', 'Intermediate', 'Advanced')),
    duration          VARCHAR(50),          -- e.g. "2 hrs", stored as display text
 
    created_by        UUID REFERENCES college_admins(id) ON DELETE SET NULL,
 
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
 
    CONSTRAINT uq_modules_college_name UNIQUE (college_id, name)
);
 
CREATE INDEX idx_modules_college_id ON modules(college_id);
CREATE INDEX idx_modules_level      ON modules(level);
 
CREATE TRIGGER trg_modules_updated_at
BEFORE UPDATE ON modules
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();
 
-- Module questions: questions imported from file, linked to a module
-- Each question inherits difficulty from the module level
-- (Beginner → Easy, Intermediate → Medium, Advanced → Hard)


-- Add same to module_questions
ALTER TABLE public.module_questions
    ADD COLUMN IF NOT EXISTS correct_option VARCHAR(10),
    ADD COLUMN IF NOT EXISTS options        JSONB;