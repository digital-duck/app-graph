-- Notes of kind 'task': ad-hoc to-dos, with or without a project, that can be ticked off. Runs after 010_contacts.
-- A rebuild of notes (the kind check changes), so its search index and triggers are made again.
CREATE TABLE notes_new (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id   INTEGER NOT NULL REFERENCES users(id)    ON DELETE CASCADE,
    project_id INTEGER          REFERENCES projects(id) ON DELETE CASCADE,
    kind       TEXT    NOT NULL DEFAULT 'note' CHECK (kind IN ('note', 'article', 'video', 'book', 'link', 'task')),
    title      TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    body       TEXT    NOT NULL DEFAULT '',
    url        TEXT    CHECK (url IS NULL OR url LIKE 'http://%' OR url LIKE 'https://%'),
    author     TEXT    NOT NULL DEFAULT '',
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT    NOT NULL DEFAULT (datetime('now')),
    done       INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
);

INSERT INTO notes_new (id, owner_id, project_id, kind, title, body, url, author, created_at, updated_at)
SELECT id, owner_id, project_id, kind, title, body, url, author, created_at, updated_at FROM notes ORDER BY id;

-- a trigger of 010_contacts names notes, so it goes while notes is rebuilt
DROP TRIGGER contact_note_in_one_scope;
DROP TABLE note_search;
DROP TABLE notes;
ALTER TABLE notes_new RENAME TO notes;
CREATE INDEX notes_by_owner   ON notes (owner_id, project_id);
CREATE INDEX notes_by_project ON notes (project_id);

CREATE VIRTUAL TABLE note_search USING fts5(title, body, author, url, content = 'notes', content_rowid = 'id');
INSERT INTO note_search (note_search) VALUES ('rebuild');

CREATE TRIGGER notes_search_insert AFTER INSERT ON notes BEGIN
    INSERT INTO note_search (rowid, title, body, author, url) VALUES (new.id, new.title, new.body, new.author, new.url);
END;
CREATE TRIGGER notes_search_delete AFTER DELETE ON notes BEGIN
    INSERT INTO note_search (note_search, rowid, title, body, author, url) VALUES ('delete', old.id, old.title, old.body, old.author, old.url);
END;
CREATE TRIGGER notes_search_update AFTER UPDATE ON notes BEGIN
    INSERT INTO note_search (note_search, rowid, title, body, author, url) VALUES ('delete', old.id, old.title, old.body, old.author, old.url);
    INSERT INTO note_search (rowid, title, body, author, url) VALUES (new.id, new.title, new.body, new.author, new.url);
END;

CREATE TRIGGER contact_note_in_one_scope BEFORE INSERT ON contact_notes
WHEN NOT EXISTS (SELECT 1 FROM contacts c, notes n
                 WHERE c.id = NEW.contact_id AND n.id = NEW.note_id AND n.project_id IS c.project_id
                   AND (c.project_id IS NOT NULL OR c.owner_id = n.owner_id))
BEGIN
    SELECT RAISE(ABORT, 'a note can only link contacts of its own project, or its owner''s personal contacts');
END;
