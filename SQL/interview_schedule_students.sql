CREATE TABLE interview_schedule_students (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    schedule_id       UUID NOT NULL REFERENCES interview_schedules(id) ON DELETE CASCADE,
    student_id        UUID NOT NULL REFERENCES students(id) ON DELETE CASCADE,
 
    -- Per-student status (can differ from the overall schedule status)
    status            VARCHAR(20) NOT NULL DEFAULT 'Pending'
                      CHECK (status IN ('Pending', 'Completed', 'Absent', 'Cancelled')),
 
    notified_at       TIMESTAMPTZ,   -- when the email notification was sent
 
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
 
    CONSTRAINT uq_schedule_student UNIQUE (schedule_id, student_id)
);
 
CREATE INDEX idx_iss_schedule_id ON interview_schedule_students(schedule_id);
CREATE INDEX idx_iss_student_id  ON interview_schedule_students(student_id);
 
CREATE TRIGGER trg_iss_updated_at
BEFORE UPDATE ON interview_schedule_students
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

ALTER TABLE public.interview_schedule_students
    ADD CONSTRAINT interview_schedule_students_schedule_id_fkey
    FOREIGN KEY (schedule_id)
    REFERENCES public.interview_schedules(id)
    ON DELETE CASCADE;

UPDATE interview_schedule_students AS iss
SET status = 'Completed'
FROM interview_results AS ir
WHERE iss.schedule_id = ir.schedule_id
  AND iss.student_id  = ir.student_id
  AND iss.status != 'Completed';