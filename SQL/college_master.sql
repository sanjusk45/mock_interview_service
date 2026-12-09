CREATE TABLE IF NOT EXISTS college_master (

    id SERIAL PRIMARY KEY,

    college_name VARCHAR(255) NOT NULL UNIQUE,

    college_code VARCHAR(50) NOT NULL UNIQUE,

    university_id INTEGER NOT NULL
        REFERENCES universities(id)
        ON DELETE RESTRICT,

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_college_master_university_id
ON college_master(university_id);

INSERT INTO college_master (
    college_name,
    college_code,
    university_id
)
VALUES
    ('AAA College of Engineering and Technology', '9537', 1),

    ('Alagappa Chettiar Government College of Engineering and Technology', '9176', 1),

    ('A.K.T. Memorial College of Engineering and Technology', '4201', 1),

    ('A.R. College of Engineering and Technology', '9501', 1),

    ('A.R. Engineering College', '4203', 1),

    ('A.R.J. College of Engineering and Technology', '8201', 1),

    ('A.V.C. College of Engineering', '8203', 1),

    ('Aalim Muhammed Salegh College of Engineering', '1101', 1),

    ('Adhi College of Engineering and Technology', '4101', 1),

    ('Adhiparasakthi Engineering College', '4204', 1),

    ('Adhiyamaan College of Engineering', '6176', 1),

    ('Adithya Institute of Technology', '7101', 1),

    ('Agni College of Technology', '3128', 1),

    ('Anand Institute of Higher Technology', '3101', 1),

    ('Angel College of Engineering and Technology', '7103', 1),

    ('Annai College of Engineering and Technology', '8205', 1),

    ('Apollo Engineering College', '2102', 1),

    ('Bannari Amman Institute of Technology', '7376', 1),

    ('Bharathidasan Engineering College', '5105', 1),

    ('Builders Engineering College', '7303', 1),

    ('E.G.S. Pillay Engineering College', '8208', 1),

    ('Easwari Engineering College', '3106', 1),

    ('Einstein College of Engineering', '9506', 1),

    ('Erode Sengunthar Engineering College', '7304', 1),

    ('Excel Engineering College', '7309', 1)

SELECT * FROM college_master;

ON CONFLICT (college_code) DO NOTHING;