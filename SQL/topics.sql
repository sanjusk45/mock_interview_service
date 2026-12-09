CREATE TABLE topics (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    domain_id         UUID NOT NULL REFERENCES domains(id) ON DELETE CASCADE,
 
    name              VARCHAR(255) NOT NULL,
    questions_count   INTEGER NOT NULL DEFAULT 0,
 
    -- Reference file upload (optional). Store the actual file in object
    -- storage (S3 / GCS / Supabase Storage / etc.) and keep only the
    -- pointer + metadata here — never store file bytes in Postgres.
	
    attachment_name        VARCHAR(255),   -- original filename shown to users, e.g. "dp-notes.pdf"
    attachment_url         TEXT,           -- public or signed URL to fetch/download the file
    attachment_storage_key TEXT,           -- internal bucket/object key, used to delete/regenerate signed URLs
    attachment_mime_type   VARCHAR(100),   -- e.g. "application/pdf", "image/png"
    attachment_size_bytes  BIGINT,         -- file size, for showing "2.4 MB" in the UI
 
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
 
    -- A domain shouldn't have the same topic name twice
    CONSTRAINT uq_topics_domain_name UNIQUE (domain_id, name)
);
 
CREATE INDEX idx_topics_domain_id ON topics(domain_id);
 
CREATE TRIGGER trg_topics_updated_at
BEFORE UPDATE ON topics
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();
 