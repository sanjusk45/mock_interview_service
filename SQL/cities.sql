CREATE TABLE IF NOT EXISTS cities (
    id          SERIAL PRIMARY KEY,

    district_id INTEGER NOT NULL
                REFERENCES districts(id)
                ON DELETE CASCADE,

    name        VARCHAR(100) NOT NULL,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,

    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_cities_district_name
        UNIQUE (district_id, name)
);

CREATE INDEX IF NOT EXISTS idx_cities_district_id
    ON cities(district_id);


INSERT INTO cities (district_id, name)
VALUES
    (1, 'Chennai'),
    (1, 'Ambattur'),
    (1, 'Avadi'),
    (1, 'Sholinganallur'),
    (1, 'Perambur'),
    (1, 'Velachery'),
    (1, 'Anna Nagar'),
    (1, 'T. Nagar'),
    (1, 'Adyar')
ON CONFLICT (district_id, name) DO NOTHING;