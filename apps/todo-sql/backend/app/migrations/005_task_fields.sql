-- Status, priority, assignment and dates for tasks. Runs after 004_projects.
-- `completed` becomes `status`. An assignee is always a member of the task's own project.
CREATE TABLE tasks_new (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id   INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title        TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    description  TEXT    NOT NULL DEFAULT '',
    status       TEXT    NOT NULL DEFAULT 'backlog' CHECK (status IN ('backlog', 'in_progress', 'done')),
    priority     INTEGER NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 3),
    assignee_id  INTEGER,
    creator_id   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    due_date     TEXT,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    FOREIGN KEY (project_id, assignee_id) REFERENCES project_members(project_id, user_id)
);

INSERT INTO tasks_new (id, project_id, title, status)
SELECT id, project_id, title, CASE completed WHEN 1 THEN 'done' ELSE 'backlog' END FROM tasks ORDER BY id;

DROP TABLE tasks;
ALTER TABLE tasks_new RENAME TO tasks;
CREATE INDEX tasks_by_project ON tasks (project_id);
CREATE INDEX tasks_by_assignee ON tasks (assignee_id);

CREATE TRIGGER unassign_removed_member
BEFORE DELETE ON project_members
BEGIN
    UPDATE tasks SET assignee_id = NULL WHERE project_id = OLD.project_id AND assignee_id = OLD.user_id;
END;

-- A viewer cannot work on tasks; finished ones keep their name.
CREATE TRIGGER unassign_new_viewer
AFTER UPDATE OF role ON project_members WHEN NEW.role = 'viewer'
BEGIN
    UPDATE tasks SET assignee_id = NULL
    WHERE project_id = NEW.project_id AND assignee_id = NEW.user_id AND status <> 'done';
END;
