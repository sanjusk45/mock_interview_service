CREATE TABLE IF NOT EXISTS states (
    id          SERIAL PRIMARY KEY,

    country_id  INTEGER NOT NULL
                REFERENCES countries(id)
                ON DELETE CASCADE,

    name        VARCHAR(100) NOT NULL,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,

    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_states_country_name
        UNIQUE (country_id, name)
);

CREATE INDEX IF NOT EXISTS idx_states_country_id
    ON states(country_id);

INSERT INTO states (country_id, name)
SELECT
    id,
    'Tamil Nadu'
FROM countries
WHERE code = 'IND'
ON CONFLICT (country_id, name) DO NOTHING;