import type { Task } from "../src/tasksApi";

export function task(fields: Partial<Task> = {}): Task {
  return {
    id: 1, project_id: 7, title: "buy milk", description: "", status: "backlog", priority: 2, assignee_id: null,
    assignee_email: null, creator_id: 1, due_date: null, created_at: "2026-12-05 10:00:00", completed_at: null, milestone_id: null, tags: [], depends_on: [], blocked: false, ...fields,
  };
}

export function note(over: Partial<import("../src/notesApi").Note> = {}): import("../src/notesApi").Note {
  return {
    id: 1, owner_id: 5, owner_email: "a@b.co", project_id: null, project_name: null, kind: "note", done: false, title: "A note", body: "",
    url: null, author: "", tags: [], created_at: "2027-03-01 09:00:00", updated_at: "2027-03-01 09:00:00", can_edit: true, ...over,
  };
}

export function contact(over: Partial<import("../src/contactsApi").Contact> = {}): import("../src/contactsApi").Contact {
  return {
    id: 1, owner_id: 5, project_id: null, project_name: null, kind: "person", name: "Ann Lee", organisation: "", job_title: "",
    notes: "", details: [], tags: [], tasks: [], linked_notes: [], created_at: "2027-03-01 09:00:00",
    updated_at: "2027-03-01 09:00:00", can_edit: true, ...over,
  };
}
