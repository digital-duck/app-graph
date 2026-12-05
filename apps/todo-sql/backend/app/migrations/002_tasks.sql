-- todos become tasks. A rebuild rather than a rename, so tables created without constraints gain them.
CREATE TABLE tasks (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    title     TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1))
);

INSERT INTO tasks (id, title, completed)
SELECT id, title, completed FROM todos ORDER BY id;

DROP TABLE todos;
