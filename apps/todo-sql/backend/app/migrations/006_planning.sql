-- Milestones and task dependencies. Runs after 005_task_fields.
CREATE TABLE milestones (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name       TEXT    NOT NULL CHECK (length(trim(name)) > 0),
    due_date   TEXT
);
CREATE INDEX milestones_by_project ON milestones (project_id);

-- deleting a milestone leaves its tasks without one
ALTER TABLE tasks ADD COLUMN milestone_id INTEGER REFERENCES milestones(id) ON DELETE SET NULL;
CREATE INDEX tasks_by_milestone ON tasks (milestone_id);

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

-- task_id cannot start until depends_on_id is done
CREATE TABLE task_dependencies (
    task_id       INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    depends_on_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, depends_on_id),
    CHECK (task_id <> depends_on_id)
);
CREATE INDEX task_dependencies_by_dependency ON task_dependencies (depends_on_id);

CREATE TRIGGER dependency_in_one_project
BEFORE INSERT ON task_dependencies
WHEN (SELECT project_id FROM tasks WHERE id = NEW.task_id) IS NOT (SELECT project_id FROM tasks WHERE id = NEW.depends_on_id)
BEGIN
    SELECT RAISE(ABORT, 'a task can only depend on a task of its own project');
END;
