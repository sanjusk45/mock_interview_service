CREATE TABLE interview_results (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Link to the specific student's schedule entry
    schedule_id       UUID NOT NULL REFERENCES interview_schedules(id) ON DELETE CASCADE,
    student_id        UUID NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    domain_id         UUID NOT NULL REFERENCES domains(id) ON DELETE RESTRICT,

    score             NUMERIC(5, 2) NOT NULL,  -- e.g. 87.50
    duration          INTERVAL NOT NULL,        -- e.g. '00:45:00' (45 minutes)

    verdict           VARCHAR(20) NOT NULL
                      CHECK (verdict IN ('Excellent', 'Strong', 'Average', 'Poor')),

    interviewed_at    DATE NOT NULL,

    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),

    -- One result per student per schedule
    CONSTRAINT uq_result_schedule_student UNIQUE (schedule_id, student_id)
);

CREATE INDEX idx_results_student_id   ON interview_results(student_id);
CREATE INDEX idx_results_schedule_id  ON interview_results(schedule_id);
CREATE INDEX idx_results_domain_id    ON interview_results(domain_id);
CREATE INDEX idx_results_verdict      ON interview_results(verdict);
CREATE INDEX idx_results_interviewed_at ON interview_results(interviewed_at);

CREATE TRIGGER trg_results_updated_at
BEFORE UPDATE ON interview_results
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

ALTER TABLE public.interview_results
    ADD CONSTRAINT interview_results_schedule_id_fkey
    FOREIGN KEY (schedule_id)
    REFERENCES public.interview_schedules(id)
    ON DELETE CASCADE;

ALTER TABLE interview_results ADD COLUMN start_photo_url VARCHAR(255);
 