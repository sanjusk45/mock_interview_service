CREATE TABLE IF NOT EXISTS districts (
    id          SERIAL PRIMARY KEY,

    states_id    INTEGER NOT NULL
                REFERENCES states(id)
                ON DELETE CASCADE,

    name        VARCHAR(100) NOT NULL,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,

    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_districts_state_name
        UNIQUE (states_id, name)
);

CREATE INDEX IF NOT EXISTS idx_districts_state_id
    ON districts(states_id);

INSERT INTO districts (states_id, name)
VALUES
    (1, 'Chennai'),
    (1, 'Coimbatore'),
    (1, 'Madurai'),
    (1, 'Tiruchirappalli'),
    (1, 'Salem'),
    (1, 'Tirunelveli'),
    (1, 'Vellore'),
    (1, 'Erode'),
    (1, 'Thoothukudi'),
    (1, 'Dindigul'),
    (1, 'Thanjavur'),
    (1, 'Kanchipuram'),
    (1, 'Chengalpattu'),
    (1, 'Cuddalore'),
    (1, 'Villupuram'),
    (1, 'Tiruppur'),
    (1, 'Namakkal'),
    (1, 'Karur'),
    (1, 'Dharmapuri'),
    (1, 'Krishnagiri'),
    (1, 'Ramanathapuram'),
    (1, 'Sivaganga'),
    (1, 'Virudhunagar'),
    (1, 'Tenkasi'),
    (1, 'Tiruvannamalai'),
    (1, 'Kallakurichi'),
    (1, 'Tirupattur'),
    (1, 'Ranipet'),
    (1, 'Pudukkottai'),
    (1, 'Nagapattinam'),
    (1, 'Tiruvarur'),
    (1, 'Mayiladuthurai'),
    (1, 'Ariyalur'),
    (1, 'Perambalur'),
    (1, 'Nilgiris')
ON CONFLICT (states_id, name) DO NOTHING;