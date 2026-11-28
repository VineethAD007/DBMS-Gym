-- Additive migration for admin, member, and coach/trainer authentication.
-- Preserves existing rows and does not recreate the existing database.

BEGIN;

ALTER TABLE members
    ADD COLUMN IF NOT EXISTS password_hash TEXT;

ALTER TABLE trainers
    ADD COLUMN IF NOT EXISTS password_hash TEXT;

ALTER TABLE memberships
    ADD COLUMN IF NOT EXISTS trainer_id BIGINT;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'memberships_trainer_fk'
    ) THEN
        ALTER TABLE memberships
            ADD CONSTRAINT memberships_trainer_fk
            FOREIGN KEY (trainer_id)
            REFERENCES trainers (trainer_id)
            ON DELETE SET NULL;
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_members_email ON members (email);
CREATE INDEX IF NOT EXISTS idx_trainers_email ON trainers (email);
CREATE INDEX IF NOT EXISTS idx_memberships_trainer ON memberships (trainer_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_attendance_one_open_visit
    ON attendance (member_id)
    WHERE check_out IS NULL;

COMMENT ON COLUMN members.password_hash IS
    'Secure Werkzeug password hash for member login. NULL until the admin provisions the account.';
COMMENT ON COLUMN trainers.password_hash IS
    'Secure Werkzeug password hash for coach/trainer login. NULL until the admin provisions the account.';
COMMENT ON COLUMN memberships.trainer_id IS
    'Optional coach/trainer assigned to this membership.';

COMMIT;
