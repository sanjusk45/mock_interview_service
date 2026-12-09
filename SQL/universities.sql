CREATE TABLE IF NOT EXISTS universities (

    id SERIAL PRIMARY KEY,

    name VARCHAR(255) NOT NULL UNIQUE,

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO universities (name)
VALUES
    ('Anna University'),
    ('University of Madras'),
    ('Bharathiar University'),
    ('Bharathidasan University'),
    ('Madurai Kamaraj University'),
    ('Manonmaniam Sundaranar University'),
    ('Alagappa University'),
    ('Annamalai University'),
    ('Periyar University')
ON CONFLICT (name) DO NOTHING;