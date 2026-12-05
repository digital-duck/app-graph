-- Contacts: people and organisations who are not users, with any number of emails, phones, addresses and web
-- addresses, linked to tasks and notes. Runs after 009_collaboration.
-- A contact with no project is personal (only its owner sees it); a project contact is seen by the project's members.
CREATE TABLE contacts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id     INTEGER NOT NULL REFERENCES users(id)    ON DELETE CASCADE,
    project_id   INTEGER          REFERENCES projects(id) ON DELETE CASCADE,
    kind         TEXT    NOT NULL DEFAULT 'person' CHECK (kind IN ('person', 'organisation')),
    name         TEXT    NOT NULL CHECK (length(trim(name)) > 0),
    organisation TEXT    NOT NULL DEFAULT '',
    job_title    TEXT    NOT NULL DEFAULT '',
    notes        TEXT    NOT NULL DEFAULT '',
    revision     INTEGER NOT NULL DEFAULT 1,      -- grows with every save, of the contact or of its details and tags
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX contacts_by_owner   ON contacts (owner_id, project_id);
CREATE INDEX contacts_by_project ON contacts (project_id);

-- one row per email, phone, postal address or web address; the first of a kind (by position) is the primary one
CREATE TABLE contact_details (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    kind       TEXT    NOT NULL CHECK (kind IN ('email', 'phone', 'address', 'url')),
    label      TEXT    NOT NULL DEFAULT '',
    value      TEXT    NOT NULL CHECK (length(trim(value)) > 0),
    position   INTEGER NOT NULL,
    CHECK (kind <> 'url' OR value LIKE 'http://%' OR value LIKE 'https://%')
);
CREATE INDEX contact_details_by_contact ON contact_details (contact_id, position);

CREATE TABLE contact_tags (
    contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    name       TEXT    NOT NULL COLLATE NOCASE CHECK (length(trim(name)) > 0 AND instr(name, char(31)) = 0),
    PRIMARY KEY (contact_id, name)
);

CREATE TABLE contact_tasks (
    contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    task_id    INTEGER NOT NULL REFERENCES tasks(id)    ON DELETE CASCADE,
    PRIMARY KEY (contact_id, task_id)
);
CREATE INDEX contact_tasks_by_task ON contact_tasks (task_id);

CREATE TABLE contact_notes (
    contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    note_id    INTEGER NOT NULL REFERENCES notes(id)    ON DELETE CASCADE,
    PRIMARY KEY (contact_id, note_id)
);
CREATE INDEX contact_notes_by_note ON contact_notes (note_id);

-- a link never crosses projects: neither contacts, tasks nor notes ever move, so checking the insert is enough
CREATE TRIGGER contact_task_in_one_project BEFORE INSERT ON contact_tasks
WHEN NOT EXISTS (SELECT 1 FROM contacts c, tasks t
                 WHERE c.id = NEW.contact_id AND t.id = NEW.task_id AND t.project_id = c.project_id)
BEGIN
    SELECT RAISE(ABORT, 'a task can only link contacts of its own project');
END;

CREATE TRIGGER contact_note_in_one_scope BEFORE INSERT ON contact_notes
WHEN NOT EXISTS (SELECT 1 FROM contacts c, notes n
                 WHERE c.id = NEW.contact_id AND n.id = NEW.note_id AND n.project_id IS c.project_id
                   AND (c.project_id IS NOT NULL OR c.owner_id = n.owner_id))
BEGIN
    SELECT RAISE(ABORT, 'a note can only link contacts of its own project, or its owner''s personal contacts');
END;

-- A regular FTS5 table (not external content): the details live in child rows. rowid = contacts.id.
CREATE VIRTUAL TABLE contact_search USING fts5(name, organisation, notes, details);

CREATE TRIGGER contacts_search_insert AFTER INSERT ON contacts BEGIN
    INSERT INTO contact_search (rowid, name, organisation, notes, details)
    VALUES (new.id, new.name, new.organisation || ' ' || new.job_title, new.notes, '');
END;
CREATE TRIGGER contacts_search_update AFTER UPDATE OF name, organisation, job_title, notes ON contacts BEGIN
    UPDATE contact_search SET name = new.name, organisation = new.organisation || ' ' || new.job_title, notes = new.notes
    WHERE rowid = new.id;
END;
CREATE TRIGGER contacts_search_delete AFTER DELETE ON contacts BEGIN
    DELETE FROM contact_search WHERE rowid = old.id;
END;
CREATE TRIGGER contact_details_search_insert AFTER INSERT ON contact_details BEGIN
    UPDATE contact_search SET details = (SELECT coalesce(group_concat(value, ' '), '') FROM contact_details WHERE contact_id = new.contact_id)
    WHERE rowid = new.contact_id;
END;
CREATE TRIGGER contact_details_search_delete AFTER DELETE ON contact_details BEGIN
    UPDATE contact_search SET details = (SELECT coalesce(group_concat(value, ' '), '') FROM contact_details WHERE contact_id = old.contact_id)
    WHERE rowid = old.contact_id;
END;
CREATE TRIGGER contact_details_search_update AFTER UPDATE ON contact_details BEGIN
    UPDATE contact_search SET details = (SELECT coalesce(group_concat(value, ' '), '') FROM contact_details WHERE contact_id = new.contact_id)
    WHERE rowid = new.contact_id;
END;

-- the history learns a new subject: SQLite cannot change a CHECK, so the table is rebuilt
CREATE TABLE activity_new (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    actor_id   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    subject    TEXT    NOT NULL CHECK (subject IN ('project', 'member', 'task', 'dependency', 'milestone', 'comment', 'note', 'contact')),
    action     TEXT    NOT NULL CHECK (action IN ('added', 'changed', 'removed')),
    summary    TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO activity_new (id, project_id, actor_id, subject, action, summary, created_at)
SELECT id, project_id, actor_id, subject, action, summary, created_at FROM activity;
DROP TABLE activity;
ALTER TABLE activity_new RENAME TO activity;
CREATE INDEX activity_by_project ON activity (project_id, id);
