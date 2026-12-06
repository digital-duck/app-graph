-- Records who changed what, into the tables of 009_collaboration and 010_contacts. TEMP triggers: they exist on one connection, where temp.actor holds the signed-in user, so a
-- change and its history entry commit together, whichever route makes the change. Other programs that open the database
-- are not affected. A removal that is only the echo of removing something larger (the tasks of a deleted project, the
-- comments of a deleted task) is not recorded: its parent is already gone.

CREATE TEMP TRIGGER IF NOT EXISTS watch_project_added AFTER INSERT ON main.projects BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.id, (SELECT id FROM actor), 'project', 'added', 'created the project "' || NEW.name || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_project_changed AFTER UPDATE ON main.projects
WHEN OLD.name IS NOT NEW.name OR OLD.description IS NOT NEW.description OR OLD.status IS NOT NEW.status
  OR OLD.start_date IS NOT NEW.start_date OR OLD.due_date IS NOT NEW.due_date
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.id, (SELECT id FROM actor), 'project', 'changed', 'changed the project: ' || rtrim(
        CASE WHEN OLD.name IS NOT NEW.name THEN 'renamed to "' || NEW.name || '", ' ELSE '' END ||
        CASE WHEN OLD.description IS NOT NEW.description THEN 'description, ' ELSE '' END ||
        CASE WHEN OLD.status IS NOT NEW.status THEN 'status ' || replace(OLD.status, '_', ' ') || ' → ' || replace(NEW.status, '_', ' ') || ', ' ELSE '' END ||
        CASE WHEN OLD.start_date IS NOT NEW.start_date THEN 'start ' || coalesce(NEW.start_date, 'cleared') || ', ' ELSE '' END ||
        CASE WHEN OLD.due_date IS NOT NEW.due_date THEN 'due ' || coalesce(NEW.due_date, 'cleared') || ', ' ELSE '' END, ', '));
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_member_added AFTER INSERT ON main.project_members BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'member', 'added',
            'added ' || (SELECT email FROM users WHERE id = NEW.user_id) || ' as ' || NEW.role);
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_member_changed AFTER UPDATE ON main.project_members WHEN OLD.role IS NOT NEW.role BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'member', 'changed',
            'changed ' || (SELECT email FROM users WHERE id = NEW.user_id) || ' from ' || OLD.role || ' to ' || NEW.role);
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_member_removed AFTER DELETE ON main.project_members
WHEN EXISTS (SELECT 1 FROM projects WHERE id = OLD.project_id)
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (OLD.project_id, (SELECT id FROM actor), 'member', 'removed',
            'removed ' || (SELECT email FROM users WHERE id = OLD.user_id));
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_task_added AFTER INSERT ON main.tasks WHEN NEW.project_id IS NOT NULL BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'task', 'added', 'added the task "' || NEW.title || '"');
END;

-- deleting a project also updates its tasks on the way (members and milestones go first): the EXISTS skips those
CREATE TEMP TRIGGER IF NOT EXISTS watch_task_changed AFTER UPDATE ON main.tasks
WHEN EXISTS (SELECT 1 FROM projects WHERE id = NEW.project_id) AND (
     OLD.title IS NOT NEW.title OR OLD.description IS NOT NEW.description OR OLD.status IS NOT NEW.status
  OR OLD.priority IS NOT NEW.priority OR OLD.assignee_id IS NOT NEW.assignee_id OR OLD.due_date IS NOT NEW.due_date
  OR OLD.milestone_id IS NOT NEW.milestone_id)
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'task', 'changed', 'changed the task "' || NEW.title || '": ' || rtrim(
        CASE WHEN OLD.title IS NOT NEW.title THEN 'renamed from "' || OLD.title || '", ' ELSE '' END ||
        CASE WHEN OLD.description IS NOT NEW.description THEN 'description, ' ELSE '' END ||
        CASE WHEN OLD.status IS NOT NEW.status THEN 'status ' || replace(OLD.status, '_', ' ') || ' → ' || replace(NEW.status, '_', ' ') || ', ' ELSE '' END ||
        CASE WHEN OLD.priority IS NOT NEW.priority THEN 'priority ' || OLD.priority || ' → ' || NEW.priority || ', ' ELSE '' END ||
        CASE WHEN OLD.assignee_id IS NOT NEW.assignee_id THEN
            'assignee ' || coalesce((SELECT email FROM users WHERE id = NEW.assignee_id), 'nobody') || ', ' ELSE '' END ||
        CASE WHEN OLD.due_date IS NOT NEW.due_date THEN 'due ' || coalesce(NEW.due_date, 'cleared') || ', ' ELSE '' END ||
        CASE WHEN OLD.milestone_id IS NOT NEW.milestone_id THEN
            'milestone ' || coalesce((SELECT name FROM milestones WHERE id = NEW.milestone_id), 'cleared') || ', ' ELSE '' END, ', '));
END;

-- a personal task moved into a project is that project's new task
CREATE TEMP TRIGGER IF NOT EXISTS watch_task_moved AFTER UPDATE OF project_id ON main.tasks
WHEN OLD.project_id IS NULL AND NEW.project_id IS NOT NULL
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'task', 'added', 'added the task "' || NEW.title || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_task_removed AFTER DELETE ON main.tasks
WHEN EXISTS (SELECT 1 FROM projects WHERE id = OLD.project_id)
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (OLD.project_id, (SELECT id FROM actor), 'task', 'removed', 'deleted the task "' || OLD.title || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_dependency_added AFTER INSERT ON main.task_dependencies BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    SELECT t.project_id, (SELECT id FROM actor), 'dependency', 'added', 'made "' || t.title || '" wait for "' || b.title || '"'
    FROM tasks t, tasks b WHERE t.id = NEW.task_id AND b.id = NEW.depends_on_id;
END;

-- the join finds nothing when either task is gone, so deleting a task records only the task
CREATE TEMP TRIGGER IF NOT EXISTS watch_dependency_removed AFTER DELETE ON main.task_dependencies BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    SELECT t.project_id, (SELECT id FROM actor), 'dependency', 'removed', '"' || t.title || '" no longer waits for "' || b.title || '"'
    FROM tasks t, tasks b WHERE t.id = OLD.task_id AND b.id = OLD.depends_on_id
      AND EXISTS (SELECT 1 FROM projects WHERE id = t.project_id);
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_milestone_added AFTER INSERT ON main.milestones BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'milestone', 'added', 'added the milestone "' || NEW.name || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_milestone_changed AFTER UPDATE ON main.milestones
WHEN OLD.name IS NOT NEW.name OR OLD.due_date IS NOT NEW.due_date
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'milestone', 'changed', 'changed the milestone "' || NEW.name || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_milestone_removed AFTER DELETE ON main.milestones
WHEN EXISTS (SELECT 1 FROM projects WHERE id = OLD.project_id)
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (OLD.project_id, (SELECT id FROM actor), 'milestone', 'removed', 'deleted the milestone "' || OLD.name || '"');
END;

-- notes: only those of a project have a history
CREATE TEMP TRIGGER IF NOT EXISTS watch_note_added AFTER INSERT ON main.notes WHEN NEW.project_id IS NOT NULL BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'note', 'added', 'added the ' || NEW.kind || ' "' || NEW.title || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_note_changed AFTER UPDATE ON main.notes
WHEN NEW.project_id IS NOT NULL AND (OLD.title IS NOT NEW.title OR OLD.kind IS NOT NEW.kind OR OLD.body IS NOT NEW.body
  OR OLD.url IS NOT NEW.url OR OLD.author IS NOT NEW.author)
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'note', 'changed', 'changed the ' || NEW.kind || ' "' || NEW.title || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_note_removed AFTER DELETE ON main.notes
WHEN OLD.project_id IS NOT NULL AND EXISTS (SELECT 1 FROM projects WHERE id = OLD.project_id)
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (OLD.project_id, (SELECT id FROM actor), 'note', 'removed', 'deleted the ' || OLD.kind || ' "' || OLD.title || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_comment_added AFTER INSERT ON main.comments BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    SELECT project_id, (SELECT id FROM actor), 'comment', 'added', 'commented on "' || title || '"'
    FROM (SELECT project_id, title FROM tasks WHERE id = NEW.task_id
          UNION ALL SELECT project_id, title FROM notes WHERE id = NEW.note_id)
    WHERE project_id IS NOT NULL;
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_comment_removed AFTER DELETE ON main.comments BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    SELECT project_id, (SELECT id FROM actor), 'comment', 'removed', 'deleted a comment on "' || title || '"'
    FROM (SELECT project_id, title FROM tasks WHERE id = OLD.task_id
          UNION ALL SELECT project_id, title FROM notes WHERE id = OLD.note_id)
    WHERE project_id IS NOT NULL AND EXISTS (SELECT 1 FROM projects WHERE id = project_id);
END;

-- contacts: only those of a project have a history. A save bumps revision, so one entry covers details and tags too;
-- the history never copies an email, phone or address
CREATE TEMP TRIGGER IF NOT EXISTS watch_contact_added AFTER INSERT ON main.contacts WHEN NEW.project_id IS NOT NULL BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'contact', 'added', 'added the contact "' || NEW.name || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_contact_changed AFTER UPDATE ON main.contacts
WHEN NEW.project_id IS NOT NULL AND OLD.revision IS NOT NEW.revision
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (NEW.project_id, (SELECT id FROM actor), 'contact', 'changed', 'changed the contact "' || NEW.name || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_contact_removed AFTER DELETE ON main.contacts
WHEN OLD.project_id IS NOT NULL AND EXISTS (SELECT 1 FROM projects WHERE id = OLD.project_id)
BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    VALUES (OLD.project_id, (SELECT id FROM actor), 'contact', 'removed', 'deleted the contact "' || OLD.name || '"');
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_contact_task_added AFTER INSERT ON main.contact_tasks BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    SELECT t.project_id, (SELECT id FROM actor), 'contact', 'added', 'linked "' || c.name || '" to "' || t.title || '"'
    FROM contacts c, tasks t WHERE c.id = NEW.contact_id AND t.id = NEW.task_id;
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_contact_task_removed AFTER DELETE ON main.contact_tasks BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    SELECT t.project_id, (SELECT id FROM actor), 'contact', 'removed', 'unlinked "' || c.name || '" from "' || t.title || '"'
    FROM contacts c, tasks t WHERE c.id = OLD.contact_id AND t.id = OLD.task_id
      AND EXISTS (SELECT 1 FROM projects WHERE id = t.project_id);
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_contact_note_added AFTER INSERT ON main.contact_notes BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    SELECT n.project_id, (SELECT id FROM actor), 'contact', 'added', 'linked "' || c.name || '" to "' || n.title || '"'
    FROM contacts c, notes n WHERE c.id = NEW.contact_id AND n.id = NEW.note_id AND n.project_id IS NOT NULL;
END;

CREATE TEMP TRIGGER IF NOT EXISTS watch_contact_note_removed AFTER DELETE ON main.contact_notes BEGIN
    INSERT INTO activity (project_id, actor_id, subject, action, summary)
    SELECT n.project_id, (SELECT id FROM actor), 'contact', 'removed', 'unlinked "' || c.name || '" from "' || n.title || '"'
    FROM contacts c, notes n WHERE c.id = OLD.contact_id AND n.id = OLD.note_id AND n.project_id IS NOT NULL
      AND EXISTS (SELECT 1 FROM projects WHERE id = n.project_id);
END;
