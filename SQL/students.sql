CREATE TABLE students (

    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),


    -- Student Information
    name VARCHAR(255) NOT NULL,


    -- University Relationship
    university_id INTEGER NOT NULL
        REFERENCES universities(id)
        ON DELETE RESTRICT,


    -- College Master Relationship
    college_master_id INTEGER NOT NULL
        REFERENCES college_master(id)
        ON DELETE RESTRICT,


    -- College Account Relationship
    college_id UUID
        REFERENCES colleges(id)
        ON DELETE SET NULL,


    -- College Name
    college_name VARCHAR(255) NOT NULL,


    -- Department
    department_id UUID
        REFERENCES departments(id)
        ON DELETE SET NULL,

    department_name VARCHAR(255),


    -- Registration
    reg_no VARCHAR(50) NOT NULL,


    -- Contact
    phone VARCHAR(20) NOT NULL,

    email VARCHAR(255) NOT NULL UNIQUE,


    -- Account
    password_hash TEXT NOT NULL,

    role VARCHAR(50) NOT NULL DEFAULT 'STUDENT',

    fcm_token TEXT,


    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,


    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),


    -- Registration number unique within a college
    CONSTRAINT uq_students_college_regno
        UNIQUE (college_master_id, reg_no)
);
 
CREATE INDEX idx_students_college_id ON students(college_id);
CREATE INDEX idx_students_department_id ON students(department_id);
CREATE INDEX idx_students_email ON students(email);
 
CREATE TRIGGER trg_students_updated_at
BEFORE UPDATE ON students
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();


 
SELECT * FROM students;