CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Seed default rulebooks (inserted after Alembic migrations run at app startup)
-- This file handles pre-migration setup only.

-- The actual rulebook seeding is handled by the application on first startup
-- via the alembic migration + app initialization logic.
-- See backend/app/main.py for the startup seed logic.
