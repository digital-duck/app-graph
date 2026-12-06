-- A task note has a status like a project task (backlog, in_progress, done) instead of a done flag. Runs after 012_user_soft_delete.
-- Needs SQLite 3.35 or newer (DROP COLUMN).
ALTER TABLE notes ADD COLUMN status TEXT NOT NULL DEFAULT 'backlog' CHECK (status IN ('backlog', 'in_progress', 'done'));
UPDATE notes SET status = 'done' WHERE done = 1;
ALTER TABLE notes DROP COLUMN done;
