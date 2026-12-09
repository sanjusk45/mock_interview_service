CREATE TABLE interview_schedules (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 
    -- Scoped to a college and department
    college_id        UUID NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
    department_id     UUID NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
 
    -- Linked to the domains table (already exists) instead of free text
    domain_id         UUID NOT NULL REFERENCES domains(id) ON DELETE RESTRICT,
 
    type              VARCHAR(20) NOT NULL DEFAULT 'Technical'
                      CHECK (type IN ('MCQ', 'Voice', 'Coding', 'Technical', 'Conceptual')),
    difficulty        VARCHAR(10) NOT NULL DEFAULT 'Medium'
                      CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
 
    scheduled_date    DATE NOT NULL,
    scheduled_time    TIME NOT NULL,
 
    status            VARCHAR(20) NOT NULL DEFAULT 'Scheduled'
                      CHECK (status IN ('Scheduled', 'Ongoing', 'Completed', 'Cancelled')),
 
    -- Who created this schedule (super admin or college admin)
    created_by        UUID REFERENCES college_admins(id) ON DELETE SET NULL,
 
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
 
CREATE INDEX idx_schedules_college_id    ON interview_schedules(college_id);
CREATE INDEX idx_schedules_department_id ON interview_schedules(department_id);
CREATE INDEX idx_schedules_domain_id     ON interview_schedules(domain_id);
CREATE INDEX idx_schedules_status        ON interview_schedules(status);
CREATE INDEX idx_schedules_date          ON interview_schedules(scheduled_date);
 
CREATE TRIGGER trg_schedules_updated_at
BEFORE UPDATE ON interview_schedules
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

UPDATE interview_schedules AS s
SET status = 'Completed'
WHERE s.status NOT IN ('Completed', 'Cancelled')
  AND NOT EXISTS (
    SELECT 1 FROM interview_schedule_students AS iss
    WHERE iss.schedule_id = s.id
      AND iss.status = 'Pending'
  )
  AND EXISTS (
    SELECT 1 FROM interview_schedule_students AS iss2
    WHERE iss2.schedule_id = s.id
  );
 
-- Junction table: one schedule row → many students (all students in the dept
-- at the time of scheduling). Lets you track per-student status individually
-- e.g. one student completes while another is still pending.