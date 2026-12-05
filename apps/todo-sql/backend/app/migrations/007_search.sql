-- Tags and full-text search of tasks. Runs after 006_planning.
-- Tags belong to a project. Names are unique within it, ignoring case.
CREATE TABLE tags (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name       TEXT    NOT NULL COLLATE NOCASE CHECK (length(trim(name)) > 0 AND instr(name, char(31)) = 0),
    UNIQUE (project_id, name)
);

CREATE TABLE task_tags (
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(id)  ON DELETE CASCADE,
    PRIMARY KEY (task_id, tag_id)
);
CREATE INDEX task_tags_by_tag ON task_tags (tag_id);

CREATE TRIGGER tag_in_task_project
BEFORE INSERT ON task_tags
WHEN (SELECT project_id FROM tasks WHERE id = NEW.task_id) IS NOT (SELECT project_id FROM tags WHERE id = NEW.tag_id)
BEGIN
    SELECT RAISE(ABORT, 'a task can only carry tags of its own project');
END;

-- The index stores no text of its own: it reads title and description from tasks.
CREATE VIRTUAL TABLE task_search USING fts5(title, description, content = 'tasks', content_rowid = 'id');
INSERT INTO task_search (task_search) VALUES ('rebuild');

-- A later migration that rebuilds tasks drops these triggers and must create them again.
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
