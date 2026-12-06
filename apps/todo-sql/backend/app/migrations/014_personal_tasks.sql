-- One schema for tasks: a task may belong to no project (an ad-hoc task of its creator, who alone sees it). Runs after 013_note_status.
-- tasks is rebuilt (project_id becomes nullable), so every trigger that names it and its search index are made again.
-- Notes of kind 'task' (011) become tasks, and notes lose their status column (013): a task note becomes a task with the
-- same title, text, status and project; its tags in a project become tags of the task. A personal task has no
-- tags, comments or contact links, so those of a personal task note are dropped.
DROP TRIGGER task_milestone_in_project_insert;
DROP TRIGGER task_milestone_in_project_update;
DROP TRIGGER dependency_in_one_project;
DROP TRIGGER tag_in_task_project;
DROP TRIGGER tasks_search_insert;
DROP TRIGGER tasks_search_delete;
DROP TRIGGER tasks_search_update;
DROP TRIGGER unassign_removed_member;
DROP TRIGGER unassign_new_viewer;
DROP TRIGGER contact_task_in_one_project;
DROP TABLE task_search;

CREATE TABLE tasks_new (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id   INTEGER REFERENCES projects(id) ON DELETE CASCADE,   -- NULL: a personal task of its creator
    title        TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    description  TEXT    NOT NULL DEFAULT '',
    status       TEXT    NOT NULL DEFAULT 'backlog' CHECK (status IN ('backlog', 'in_progress', 'done')),
    priority     INTEGER NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 3),
    assignee_id  INTEGER,
    creator_id   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    due_date     TEXT,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    milestone_id INTEGER REFERENCES milestones(id) ON DELETE SET NULL,
    FOREIGN KEY (project_id, assignee_id) REFERENCES project_members(project_id, user_id),
    CHECK (project_id IS NOT NULL OR (assignee_id IS NULL AND milestone_id IS NULL))
);

INSERT INTO tasks_new (id, project_id, title, description, status, priority, assignee_id, creator_id, due_date, created_at,
                       completed_at, milestone_id)
SELECT id, project_id, title, description, status, priority, assignee_id, creator_id, due_date, created_at, completed_at,
       milestone_id
FROM tasks ORDER BY id;

-- the task notes, with the ids their tasks get
CREATE TEMP TABLE task_note_ids AS
SELECT n.id AS note_id, (SELECT coalesce(max(id), 0) FROM tasks_new) + row_number() OVER (ORDER BY n.id) AS task_id
FROM notes n WHERE n.kind = 'task';

INSERT INTO tasks_new (id, project_id, title, description, status, creator_id, created_at, completed_at)
SELECT m.task_id, n.project_id, n.title, n.body, n.status, n.owner_id,
       n.created_at, CASE WHEN n.status = 'done' THEN n.updated_at END
FROM task_note_ids m JOIN notes n ON n.id = m.note_id ORDER BY m.task_id;

INSERT OR IGNORE INTO tags (project_id, name)
SELECT DISTINCT n.project_id, g.name FROM task_note_ids m JOIN notes n ON n.id = m.note_id
JOIN note_tags g ON g.note_id = n.id WHERE n.project_id IS NOT NULL;

INSERT INTO task_tags (task_id, tag_id)
SELECT m.task_id, t.id FROM task_note_ids m JOIN notes n ON n.id = m.note_id JOIN note_tags g ON g.note_id = n.id
JOIN tags t ON t.project_id = n.project_id AND t.name = g.name WHERE n.project_id IS NOT NULL;

-- comments of a project's task note follow it to the task; the rest of what hangs on a task note goes with it
UPDATE comments SET task_id = (SELECT m.task_id FROM task_note_ids m WHERE m.note_id = comments.note_id), note_id = NULL
WHERE note_id IN (SELECT n.id FROM notes n WHERE n.kind = 'task' AND n.project_id IS NOT NULL);
DELETE FROM comments WHERE note_id IN (SELECT id FROM notes WHERE kind = 'task');
DELETE FROM contact_notes WHERE note_id IN (SELECT id FROM notes WHERE kind = 'task');
DELETE FROM note_tags WHERE note_id IN (SELECT id FROM notes WHERE kind = 'task');
DELETE FROM notes WHERE kind = 'task';
DROP TABLE task_note_ids;
ALTER TABLE notes DROP COLUMN status;

DROP TABLE tasks;
ALTER TABLE tasks_new RENAME TO tasks;
CREATE INDEX tasks_by_project  ON tasks (project_id);
CREATE INDEX tasks_by_assignee ON tasks (assignee_id);
CREATE INDEX tasks_by_milestone ON tasks (milestone_id);
CREATE INDEX tasks_by_creator  ON tasks (creator_id) WHERE project_id IS NULL;

CREATE VIRTUAL TABLE task_search USING fts5(title, description, content = 'tasks', content_rowid = 'id');
INSERT INTO task_search (task_search) VALUES ('rebuild');

CREATE TRIGGER tasks_search_insert AFTER INSERT ON tasks
BEGIN
    INSERT INTO task_search (rowid, title, description) VALUES (NEW.id, NEW.title, NEW.description);
END;

CREATE TRIGGER tasks_search_delete AFTER DELETE ON tasks
BEGIN
    INSERT INTO task_search (task_search, rowid, title, description) VALUES ('delete', OLD.id, OLD.title, OLD.description);
END;

CREATE TRIGGER tasks_search_update AFTER UPDATE OF title, description ON tasks
BEGIN
    INSERT INTO task_search (task_search, rowid, title, description) VALUES ('delete', OLD.id, OLD.title, OLD.description);
    INSERT INTO task_search (rowid, title, description) VALUES (NEW.id, NEW.title, NEW.description);
END;

CREATE TRIGGER task_milestone_in_project_insert
BEFORE INSERT ON tasks
WHEN NEW.milestone_id IS NOT NULL
 AND NOT EXISTS (SELECT 1 FROM milestones WHERE id = NEW.milestone_id AND project_id = NEW.project_id)
BEGIN
    SELECT RAISE(ABORT, 'the milestone belongs to another project');
END;

CREATE TRIGGER task_milestone_in_project_update
BEFORE UPDATE OF milestone_id, project_id ON tasks
WHEN NEW.milestone_id IS NOT NULL
 AND NOT EXISTS (SELECT 1 FROM milestones WHERE id = NEW.milestone_id AND project_id = NEW.project_id)
BEGIN
    SELECT RAISE(ABORT, 'the milestone belongs to another project');
END;

CREATE TRIGGER dependency_in_one_project
BEFORE INSERT ON task_dependencies
WHEN (SELECT project_id FROM tasks WHERE id = NEW.task_id) IS NOT (SELECT project_id FROM tasks WHERE id = NEW.depends_on_id)
  OR (SELECT project_id FROM tasks WHERE id = NEW.task_id) IS NULL
BEGIN
    SELECT RAISE(ABORT, 'a task can only depend on a task of its own project');
END;

CREATE TRIGGER tag_in_task_project
BEFORE INSERT ON task_tags
WHEN (SELECT project_id FROM tasks WHERE id = NEW.task_id) IS NOT (SELECT project_id FROM tags WHERE id = NEW.tag_id)
BEGIN
    SELECT RAISE(ABORT, 'a task can only carry tags of its own project');
END;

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

CREATE TRIGGER contact_task_in_one_project BEFORE INSERT ON contact_tasks
WHEN NOT EXISTS (SELECT 1 FROM contacts c, tasks t
                 WHERE c.id = NEW.contact_id AND t.id = NEW.task_id AND t.project_id = c.project_id)
BEGIN
    SELECT RAISE(ABORT, 'a task can only link contacts of its own project');
END;
