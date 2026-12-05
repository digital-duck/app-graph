-- Projects and membership. Runs after 003_users. Every task now belongs to a project.
CREATE TABLE projects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL CHECK (length(trim(name)) > 0),
    description TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('planned', 'active', 'on_hold', 'done', 'archived')),
    start_date  TEXT,
    due_date    TEXT,
    CHECK (start_date IS NULL OR due_date IS NULL OR due_date >= start_date)
);

CREATE TABLE project_members (
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES users(id)    ON DELETE CASCADE,
    role       TEXT    NOT NULL DEFAULT 'member' CHECK (role IN ('owner', 'manager', 'member', 'viewer')),
    PRIMARY KEY (project_id, user_id)
);

-- Tasks that predate projects go into an Inbox, owned by the first admin if there already is one.
INSERT INTO projects (name, description)
SELECT 'Inbox', 'Tasks from before projects existed' WHERE EXISTS (SELECT 1 FROM tasks);

INSERT INTO project_members (project_id, user_id, role)
SELECT projects.id, admin.id, 'owner'
FROM projects, (SELECT id FROM users WHERE is_admin = 1 ORDER BY id LIMIT 1) AS admin;

CREATE TABLE tasks_new (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title      TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    completed  INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1))
);

INSERT INTO tasks_new (id, project_id, title, completed)
SELECT tasks.id, projects.id, tasks.title, tasks.completed FROM tasks, projects ORDER BY tasks.id;

DROP TABLE tasks;
ALTER TABLE tasks_new RENAME TO tasks;
CREATE INDEX tasks_by_project ON tasks (project_id);

-- With no users yet, the first account (the admin) takes over any project that has no members.
CREATE TRIGGER first_admin_owns_unowned_projects
AFTER INSERT ON users WHEN NEW.is_admin = 1
BEGIN
    INSERT INTO project_members (project_id, user_id, role)
    SELECT id, NEW.id, 'owner' FROM projects
    WHERE id NOT IN (SELECT project_id FROM project_members);
END;
