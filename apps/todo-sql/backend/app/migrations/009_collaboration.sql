-- Collaboration: comments on tasks and notes, and the history of what changed in a project. Runs after 008_notes.
CREATE TABLE comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id    INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
    note_id    INTEGER REFERENCES notes(id) ON DELETE CASCADE,
    author_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body       TEXT    NOT NULL CHECK (length(trim(body)) > 0),
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK ((task_id IS NULL) <> (note_id IS NULL))      -- on exactly one thing
);
CREATE INDEX comments_by_task ON comments (task_id);
CREATE INDEX comments_by_note ON comments (note_id);

-- rows are written by the triggers of app/activity_triggers.sql, installed on each signed-in connection
CREATE TABLE activity (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    actor_id   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    subject    TEXT    NOT NULL CHECK (subject IN ('project', 'member', 'task', 'dependency', 'milestone', 'comment', 'note')),
    action     TEXT    NOT NULL CHECK (action IN ('added', 'changed', 'removed')),
    summary    TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX activity_by_project ON activity (project_id, id);
