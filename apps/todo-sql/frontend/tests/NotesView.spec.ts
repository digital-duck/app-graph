// Node verification: notes_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/notesApi";
import * as projects from "../src/projectsApi";
import NotesView from "../src/views/NotesView.vue";
import { note } from "./factory";

vi.mock("../src/notesApi", async (original) => ({
  ...(await original<object>()), listNotes: vi.fn(), listNoteTags: vi.fn(), createNote: vi.fn(), updateNote: vi.fn(), deleteNote: vi.fn(),
}));
vi.mock("../src/projectsApi", async (original) => ({ ...(await original<object>()), listProjects: vi.fn() }));

const project = (id: number, name: string, role: string) => ({ id, name, description: "", status: "active", start_date: null, due_date: null, role, task_count: 0, open_task_count: 0 });

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listNotes).mockResolvedValue({ total: 2, items: [note({ id: 1, title: "one" }), note({ id: 2, title: "two", can_edit: false })] });
  vi.mocked(api.listNoteTags).mockResolvedValue(["rust", "talk"]);
  vi.mocked(api.createNote).mockResolvedValue(note());
  vi.mocked(api.updateNote).mockResolvedValue(note());
  vi.mocked(api.deleteNote).mockResolvedValue(undefined);
  vi.mocked(projects.listProjects).mockResolvedValue([project(7, "Apollo", "owner"), project(8, "Gemini", "viewer")] as never);
});

async function mounted() {
  const w = mount(NotesView);
  await flushPromises();
  return w;
}
const titles = (w: Awaited<ReturnType<typeof mounted>>) => w.findAll(".note-title").map((t) => t.text());

describe("NotesView", () => {
  it("the search form has the words box, the Search button below it, and the filters below the button", async () => {
    const w = await mounted();
    const form = w.find("form.search-form");
    const kids = form.element.children;
    expect(Array.from(kids).map((k) => k.className.split(" ")[0])).toEqual(["search-row", "button-primary", "filter-row"]);
    const row = form.find(".search-row");
    expect(row.find("label.search-words input[name=q]").exists()).toBe(true);
    const button = form.find("button[type=submit]");
    expect(kids[1]).toBe(button.element);
    expect(button.classes()).toEqual(expect.arrayContaining(["button-primary", "search-button"]));
    expect(button.find("span.btn-icon").text()).toBe("🔍");
    expect(button.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(button.find("span.btn-label").text()).toBe("Search");
    const filters = form.find(".filter-row");
    expect(filters.find("button").exists()).toBe(false);
    expect(filters.find("select[name=kind]").exists()).toBe(true);
    expect(filters.find("select[name=scope]").exists()).toBe(true);
  });

  it("the add button starts with a + and the search button with a magnifier, both decorative, with their plain names kept", async () => {
    const w = await mounted();
    const add = w.find("button.note-new");
    expect(add.find("span.btn-icon").text()).toBe("+");
    expect(add.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(add.find("span.btn-label").text()).toBe("New note");
    const search = w.find("form button[type=submit].button-primary");
    expect(search.find("span.btn-icon").text()).toBe("🔍");
    expect(search.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(search.find("span.btn-label").text()).toBe("Search");
  });

  it("lists notes with a count", async () => {
    const w = await mounted();
    expect(titles(w)).toEqual(["one", "two"]);
    expect(w.find(".note-count").text()).toBe("1–2 of 2");
    expect(api.listNotes).toHaveBeenCalledWith({ q: "", kind: "", tag: "", personal: false, projectId: null, limit: 20, offset: 0 });
  });

  it("says so when there are none, and when loading fails", async () => {
    vi.mocked(api.listNotes).mockResolvedValue({ total: 0, items: [] });
    expect((await mounted()).find(".empty").text()).toContain("No notes yet");
    vi.mocked(api.listNotes).mockRejectedValue(new Error("x"));
    expect((await mounted()).find("[role=alert]").text()).toBe("Could not load notes. Is the backend running?");
  });

  it("filters by words, kind, place and tag", async () => {
    const w = await mounted();
    await w.find("input[name=q]").setValue("rust");
    await w.find("select[name=kind]").setValue("video");
    await w.find("select[name=tag]").setValue("talk");
    await w.findAll("select[name=scope] option")[2].setValue();            // Everywhere, Personal, Apollo, Gemini
    await w.find(".search-form").trigger("submit");
    await flushPromises();
    expect(api.listNotes).toHaveBeenLastCalledWith({ q: "rust", kind: "video", tag: "talk", personal: false, projectId: 7, limit: 20, offset: 0 });
    await w.findAll("select[name=scope] option")[1].setValue();
    await w.find(".search-form").trigger("submit");
    await flushPromises();
    expect(api.listNotes).toHaveBeenLastCalledWith(expect.objectContaining({ personal: true, projectId: null }));
  });

  it("pages", async () => {
    vi.mocked(api.listNotes).mockResolvedValue({ total: 45, items: [note()] });
    const w = await mounted();
    expect(w.find(".note-prev").attributes("disabled")).toBeDefined();
    await w.find(".note-next").trigger("click");
    await flushPromises();
    expect(api.listNotes).toHaveBeenLastCalledWith(expect.objectContaining({ offset: 20 }));
    expect(w.find(".note-count").text()).toBe("21–21 of 45");
  });

  it("adds a note, offering only projects where the user can write", async () => {
    const w = await mounted();
    await w.find(".note-new").trigger("click");
    expect(w.findAll(".note-editor select[name=project] option").map((o) => o.text())).toEqual(["Personal (only me)", "Apollo"]);
    await w.find(".note-editor input[name=title]").setValue("fresh");
    await w.find(".note-editor form").trigger("submit");
    await flushPromises();
    expect(api.createNote).toHaveBeenCalledWith(expect.objectContaining({ title: "fresh", projectId: null }));
    expect(w.find(".note-editor").exists()).toBe(false);
    expect(api.listNotes).toHaveBeenCalledTimes(2);
  });

  it("edits a note", async () => {
    const w = await mounted();
    await w.find(".note-edit").trigger("click");
    expect((w.find(".note-editor input[name=title]").element as HTMLInputElement).value).toBe("one");
    await w.find(".note-editor input[name=title]").setValue("uno");
    await w.find(".note-editor form").trigger("submit");
    await flushPromises();
    expect(api.updateNote).toHaveBeenCalledWith(1, expect.objectContaining({ title: "uno" }));
  });

  it("cancelling closes the form without saving", async () => {
    const w = await mounted();
    await w.find(".note-new").trigger("click");
    await w.find(".note-cancel").trigger("click");
    expect(w.find(".note-editor").exists()).toBe(false);
    expect(api.createNote).not.toHaveBeenCalled();
  });

  it("deletes a note and reloads", async () => {
    const w = await mounted();
    await w.find(".note-delete").trigger("click");
    await flushPromises();
    expect(api.deleteNote).toHaveBeenCalledWith(1);
    expect(api.listNotes).toHaveBeenCalledTimes(2);
  });

  it("explains a failed save and keeps the form open", async () => {
    vi.mocked(api.createNote).mockRejectedValue(new Error("x"));
    const w = await mounted();
    await w.find(".note-new").trigger("click");
    await w.find(".note-editor input[name=title]").setValue("fresh");
    await w.find(".note-editor form").trigger("submit");
    await flushPromises();
    expect(w.find("[role=alert]").text()).toBe("Could not save the note.");
    expect(w.find(".note-editor").exists()).toBe(true);
  });
});
