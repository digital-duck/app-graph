-- Deleting an account keeps its row, so what it owns (projects, tasks, notes, contacts, comments, history) stays.
-- deleted_at is set when an admin deletes the account and cleared when they restore it. Runs after 011_note_tasks.
ALTER TABLE users ADD COLUMN deleted_at TEXT;
