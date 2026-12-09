CREATE TABLE super_admin (
    id SERIAL PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    phone VARCHAR(20),
    role VARCHAR(50) DEFAULT 'ADMIN',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
ALTER TABLE super_admin
ADD COLUMN IF NOT EXISTS fcm_token TEXT;

VALUES ('Sanju', 'SK', 'sachinsanjai545@gmail.com', '$2b$12$PNkdGSgyxlUvBdtURgwVZuJkFY18zwP68UVpRTxI6P08EC3HWJ5vO', NULL, 'ADMIN', TRUE)
SELECT id, email, is_active, password_hash FROM super_admin WHERE email = 'sachinsanjai@gmail.com';