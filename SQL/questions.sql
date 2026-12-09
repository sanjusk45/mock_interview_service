CREATE TABLE questions (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    topic_id          UUID NOT NULL REFERENCES topics(id) ON DELETE CASCADE,

    text              TEXT NOT NULL,
    type              VARCHAR(20) NOT NULL DEFAULT 'Conceptual'
                      CHECK (type IN ('Conceptual', 'Technical', 'Design', 'Behavioral')),
    difficulty        VARCHAR(10) NOT NULL DEFAULT 'Easy'
                      CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),

    -- Optional reference file upload (same pattern as topics).
    -- File bytes go to object storage; only metadata lives here.
    attachment_name        VARCHAR(255),   -- original filename shown in the UI
    attachment_url         TEXT,           -- public or signed URL to fetch/download
    attachment_storage_key TEXT,           -- bucket/object key for delete / URL refresh
    attachment_mime_type   VARCHAR(100),   -- e.g. "application/pdf", "image/png"
    attachment_size_bytes  BIGINT,         -- for showing "2.4 MB" in the UI

    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_questions_topic_id    ON questions(topic_id);
CREATE INDEX idx_questions_type        ON questions(type);
CREATE INDEX idx_questions_difficulty  ON questions(difficulty);

CREATE TRIGGER trg_questions_updated_at
BEFORE UPDATE ON questions
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

ALTER TABLE public.questions
    DROP CONSTRAINT questions_type_check;
 
ALTER TABLE public.questions
    ADD CONSTRAINT questions_type_check
    CHECK (type IN ('MCQ', 'Voice', 'Coding', 'Conceptual', 'Technical', 'Design', 'Behavioral'));


ALTER TABLE public.questions
    ADD COLUMN IF NOT EXISTS correct_option VARCHAR(10),   -- e.g. "a", "b", "c", "d"
    ADD COLUMN IF NOT EXISTS options        JSONB;         -- e.g. [{"id":"a","label":"Queue"},...]
 