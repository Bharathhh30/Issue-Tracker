-- Creates the test database alongside auth_db on first container initialization.
-- This script runs automatically via /docker-entrypoint-initdb.d/ only when
-- the volume is first created (empty). Re-creating the volume triggers a re-run.
SELECT 'CREATE DATABASE auth_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'auth_test')
\gexec
