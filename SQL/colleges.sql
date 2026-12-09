-- ============================================================================
-- COLLEGES TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS colleges (

    -- Primary Key
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),


    -- College Master Relationship
    college_master_id INTEGER NOT NULL
        REFERENCES college_master(id)
        ON DELETE RESTRICT,


    -- University Relationship
    university_id INTEGER NOT NULL
        REFERENCES universities(id)
        ON DELETE RESTRICT,


    -- Contact Information
    email VARCHAR(255) NOT NULL UNIQUE,

    contact_number VARCHAR(20) NOT NULL,


    -- Address Information
    address_line1 VARCHAR(255),

    address_line2 VARCHAR(255),


    -- Location Relationships
    country_id INTEGER
        REFERENCES countries(id)
        ON DELETE SET NULL,

    state_id INTEGER
        REFERENCES states(id)
        ON DELETE SET NULL,

    district_id INTEGER
        REFERENCES districts(id)
        ON DELETE SET NULL,

    city_id INTEGER
        REFERENCES cities(id)
        ON DELETE SET NULL,

    pin_code VARCHAR(20),


    -- Account Information
    password_hash TEXT NOT NULL,

    role VARCHAR(50) NOT NULL DEFAULT 'COLLEGE_ADMIN',


    -- Dashboard Counts
    students_count INTEGER NOT NULL DEFAULT 0
        CHECK (students_count >= 0),

    domains_count INTEGER NOT NULL DEFAULT 0
        CHECK (domains_count >= 0),


    -- Account Status
    status VARCHAR(20) NOT NULL DEFAULT 'Pending'
        CHECK (
            status IN (
                'Pending',
                'Active',
                'Suspended',
                'Rejected'
            )
        ),


    -- Audit Information
    created_by INTEGER
        REFERENCES super_admin(id)
        ON DELETE SET NULL,

    modified_by INTEGER
        REFERENCES super_admin(id)
        ON DELETE SET NULL,


    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

