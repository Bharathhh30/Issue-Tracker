-- Creates the test database alongside project_db on first container initialization.
-- This script runs automatically via /docker-entrypoint-initdb.d/ only when
-- the volume is first created (empty). Re-creating the volume triggers a re-run.
CREATE DATABASE project_test;
