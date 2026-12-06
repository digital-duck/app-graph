// Node verification: tasks_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as notes from "../src/notesApi";
import * as api from "../src/tasksApi";
import TasksView from "../src/views/TasksView.vue";
import { note, task } from "./factory";

vi.mock("../src/notesApi", async (original) => ({
  ...(await original<object>()), listNotes: vi.fn(), createNote: vi.fn(), setNoteDone: vi.fn(), deleteNote: vi.fn(),
}));
vi.mock("../src/tasksApi", async (original) => ({ ...(await original<object>()), listMyTasks: vi.fn(), updateTask: vi.fn() }));

const mine = (over = {}) => ({ ...task(), project_name: "Apollo", role: "member", ...over });

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(notes.listNotes).mockResolvedValue({ total: 1, items: [note({ id: 4, kind: "task", title: "call bank" })] });
  vi.mocked(notes.createNote).mockResolvedValue(note());
  vi.mocked(notes.setNoteDone).mockResolvedValue(note());
  vi.mocked(notes.deleteNote).mockResolvedValue(undefined);
  vi.mocked(api.listMyTasks).mockResolvedValue([mine({ id: 1, title: "ship it" }), mine({ id: 2, title: "old", status: "done" }), mine({ id: 3, title: "peek", role: "viewer" })]);
  vi.mocked(api.updateTask).mockResolvedValue(task());
});

async function mounted() {
  const w = mount(TasksView, { global: { stubs: { RouterLink: { template: "<a><slot /></a>" } } } });
  await flushPromises();
  return w;
}

describe("TasksView", () => {
  it("lists quick tasks and the unfinished project tasks", async () => {
    const w = await mounted();
    expect(w.find(".quick-task").text()).toContain("call bank");
    expect(w.findAll(".project-task").map((r) => r.find(".note-title").text())).toEqual(["ship it", "peek"]);
    expect(notes.listNotes).toHaveBeenCalledWith({ kind: "task", done: false, limit: 100 });
    expect(api.listMyTasks).toHaveBeenCalledWith({ assignedToMe: true, status: "" });
  });

  it("adds a quick task with no project", async () => {
    const w = await mounted();
    await w.find("input[name=quick-title]").setValue("  buy stamps ");
    await w.find("form.quick-add").trigger("submit");
    await flushPromises();
    expect(notes.createNote).toHaveBeenCalledWith({ title: "buy stamps", kind: "task", body: "", url: null, author: "", tags: [], projectId: null });
    expect((w.find("input[name=quick-title]").element as HTMLInputElement).value).toBe("");
  });

  it("ticks off and deletes a quick task", async () => {
    const w = await mounted();
    await w.find(".quick-done").trigger("change");
    expect(notes.setNoteDone).toHaveBeenCalledWith(4, true);
    await w.find(".quick-delete").trigger("click");
    expect(notes.deleteNote).toHaveBeenCalledWith(4);
  });

  it("completes a project task, but not for a viewer", async () => {
    const w = await mounted();
    await w.findAll(".project-done")[0].trigger("change");
    expect(api.updateTask).toHaveBeenCalledWith(7, 1, { status: "done" });
    expect(w.findAll(".project-done")[1].attributes("disabled")).toBeDefined();
    expect(w.findAll(".project-status")).toHaveLength(1);
  });

  it("shows finished tasks on request", async () => {
    const w = await mounted();
    await w.find("input[name=show-done]").setValue(true);
    await flushPromises();
    expect(notes.listNotes).toHaveBeenLastCalledWith({ kind: "task", done: undefined, limit: 100 });
    expect(w.findAll(".project-task")).toHaveLength(3);
  });

  it("says when the backend cannot be reached", async () => {
    vi.mocked(notes.listNotes).mockRejectedValue(new Error("down"));
    expect((await mounted()).find("[role=alert]").text()).toContain("Could not load tasks");
  });
});
