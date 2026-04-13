-- =========================
-- CREATE DATABASE (SAFE)
-- =========================
DO $$
BEGIN
   IF NOT EXISTS (
      SELECT FROM pg_database WHERE datname = 'upi_fraud'
   ) THEN
      CREATE DATABASE upi_fraud;
   END IF;
END
$$;

-- =========================
-- CONNECT TO DATABASE
-- =========================
\c upi_fraud;

-- =========================
-- EXTENSIONS
-- =========================
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =========================
-- DONE
-- =========================
SELECT 'Database initialized successfully' AS status;