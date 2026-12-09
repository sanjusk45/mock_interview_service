CREATE TABLE interview_answers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    result_id UUID NOT NULL,
    round SMALLINT NOT NULL CHECK (round IN (1,2,3)),
    question_number SMALLINT NOT NULL,
    question_type VARCHAR(20) NOT NULL CHECK (question_type IN ('MCQ','Voice','Coding','Conceptual','Technical','Design','Behavioral')),
    question_text TEXT NOT NULL,
    options JSONB,
    answer_text TEXT NOT NULL,
    correct_answer TEXT,
    is_correct BOOLEAN,
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE (result_id, round, question_number)
);