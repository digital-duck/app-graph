-- Notes: free-form entries of any kind. Runs after 007_search.
-- Kinds: a note, an article or blog post, a video, a book, a link.
-- A note with no project is personal (only its owner sees it); a project note is seen by the project's members.
CREATE TABLE notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id   INTEGER NOT NULL REFERENCES users(id)    ON DELETE CASCADE,
    project_id INTEGER          REFERENCES projects(id) ON DELETE CASCADE,
    kind       TEXT    NOT NULL DEFAULT 'note' CHECK (kind IN ('note', 'article', 'video', 'book', 'link')),
    title      TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    body       TEXT    NOT NULL DEFAULT '',
    url        TEXT    CHECK (url IS NULL OR url LIKE 'http://%' OR url LIKE 'https://%'),
    author     TEXT    NOT NULL DEFAULT '',
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX notes_by_owner   ON notes (owner_id, project_id);
CREATE INDEX notes_by_project ON notes (project_id);

CREATE TABLE note_tags (
    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    name    TEXT    NOT NULL COLLATE NOCASE CHECK (length(trim(name)) > 0 AND instr(name, char(31)) = 0),
    PRIMARY KEY (note_id, name)
);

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
