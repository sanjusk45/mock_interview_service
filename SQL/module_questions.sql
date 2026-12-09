CREATE TABLE module_questions (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    module_id         UUID NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
 
    -- Link to existing topics table; topic_name kept as fallback for
    -- imported questions where the topic doesn't match an existing row
	
    topic_id          UUID REFERENCES topics(id) ON DELETE SET NULL,
    topic             VARCHAR(255) NOT NULL DEFAULT 'General',
 
    text              TEXT NOT NULL,
    type              VARCHAR(20) NOT NULL DEFAULT 'MCQ'
                      CHECK (type IN ('MCQ', 'Voice', 'Coding', 'Technical', 'Conceptual')),
    difficulty        VARCHAR(10) NOT NULL DEFAULT 'Easy'
                      CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
 
    -- File import metadata: which file this question was parsed from
    imported_from_name        VARCHAR(255),
    imported_from_storage_key TEXT,
    imported_from_mime_type   VARCHAR(100),
 
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
 
CREATE INDEX idx_module_questions_module_id   ON module_questions(module_id);
CREATE INDEX idx_module_questions_topic_id    ON module_questions(topic_id);
CREATE INDEX idx_module_questions_difficulty  ON module_questions(difficulty);
CREATE INDEX idx_module_questions_type        ON module_questions(type);
 
CREATE TRIGGER trg_module_questions_updated_at
BEFORE UPDATE ON module_questions
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();
 