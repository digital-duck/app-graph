// Node verification: tasks_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as projects from "../src/projectsApi";
import * as search from "../src/searchApi";
import * as api from "../src/tasksApi";
import TasksView from "../src/views/TasksView.vue";
import { task } from "./factory";

vi.mock("../src/searchApi", async (original) => ({ ...(await original<object>()), listTags: vi.fn() }));
vi.mock("../src/projectsApi", async (original) => ({ ...(await original<object>()), listProjects: vi.fn() }));
vi.mock("../src/tasksApi", async (original) => ({
  ...(await original<object>()), listMyTasks: vi.fn(), updateTask: vi.fn(), createPersonalTask: vi.fn(), createTask: vi.fn(), updatePersonalTask: vi.fn(), deletePersonalTask: vi.fn(),
}));

const mine = (over = {}) => ({ ...task(), project_name: "Apollo", role: "member", ...over });
const personal = (over = {}) => mine({ project_id: null, project_name: null, role: "owner", ...over });
const project = (id: number, name: string, role: string) => ({ id, name, description: "", status: "active", start_date: null, due_date: null, role, task_count: 0, open_task_count: 0 });

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listMyTasks).mockResolvedValue([
    personal({ id: 4, title: "call bank" }), mine({ id: 1, title: "ship it" }), mine({ id: 2, title: "old", status: "done" }), mine({ id: 3, title: "peek", role: "viewer" }),
  ]);
  vi.mocked(projects.listProjects).mockResolvedValue([project(7, "Apollo", "owner"), project(8, "Gemini", "viewer")] as never);
  vi.mocked(api.createPersonalTask).mockResolvedValue(task());
  vi.mocked(api.createTask).mockResolvedValue(task());
  vi.mocked(search.listTags).mockResolvedValue(["docs"]);
  vi.mocked(api.updatePersonalTask).mockResolvedValue(task());
  vi.mocked(api.deletePersonalTask).mockResolvedValue(undefined);
  vi.mocked(api.updateTask).mockResolvedValue(task());
});

async function mounted() {
  const w = mount(TasksView, { global: { stubs: { RouterLink: { template: "<a><slot /></a>" } } } });
  await flushPromises();
  return w;
}
const titles = (w: Awaited<ReturnType<typeof mounted>>) => w.findAll(".task-row .note-title").map((t) => t.text());

describe("TasksView", () => {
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
    expect(filters.find("select[name=scope]").exists()).toBe(true);
    expect(filters.find("select[name=status]").exists()).toBe(true);
    expect(filters.find("input[name=mine]").exists()).toBe(true);
    expect(filters.find("input[name=show-done]").exists()).toBe(false);
    expect(form.find("input[name=show-done]").exists()).toBe(false);
  });

  it("the add button starts with a + and the search button with a magnifier, both decorative, with their plain names kept", async () => {
    const w = await mounted();
    const add = w.find("button.task-new");
    expect(add.find("span.btn-icon").text()).toBe("+");
    expect(add.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(add.find("span.btn-label").text()).toBe("New task");
    const search = w.find("form button[type=submit].button-primary");
    expect(search.find("span.btn-icon").text()).toBe("🔍");
    expect(search.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(search.find("span.btn-label").text()).toBe("Search");
  });

  it("lists personal and project tasks in one list, without the finished ones", async () => {
    const w = await mounted();
    expect(titles(w)).toEqual(["call bank", "ship it", "peek"]);
    expect(w.find(".personal-task .task-project").text()).toBe("Personal");
    expect(w.find(".project-task .task-project").text()).toBe("Apollo");
    expect(api.listMyTasks).toHaveBeenCalledWith({ assignedToMe: false, personal: false, projectId: null, status: "", q: "", tag: "" });
    expect(w.find(".task-count").text()).toBe("3 tasks");
  });

  it("adds a personal task, or one in a project, through New task", async () => {
    const w = await mounted();
    expect(w.find("form.task-add").exists()).toBe(false);
    await w.find("button.task-new").trigger("click");
    expect(w.findAll("select[name=new-project] option").map((o) => o.text())).toEqual(["None (personal)", "Apollo"]);
    await w.find("input[name=new-title]").setValue("  buy stamps ");
    await w.find("form.task-add").trigger("submit");
    await flushPromises();
    expect(api.createPersonalTask).toHaveBeenCalledWith({ title: "buy stamps", description: "", priority: 2, due_date: null });
    expect(w.find("form.task-add").exists()).toBe(false);
    await w.find("button.task-new").trigger("click");
    await w.find("input[name=new-title]").setValue("plan");
    await w.find("select[name=new-project]").setValue(7);
    await w.find("input[name=new-due]").setValue("2030-02-02");
    await w.find("form.task-add").trigger("submit");
    await flushPromises();
    expect(api.createTask).toHaveBeenCalledWith(7, { title: "plan", description: "", priority: 2, due_date: "2030-02-02" });
  });

  it("ticks a task done through the API that matches it, but not for a viewer", async () => {
    const w = await mounted();
    const boxes = w.findAll(".task-done-box");
    await boxes[0].trigger("change");
    expect(api.updatePersonalTask).toHaveBeenCalledWith(4, { status: "done" });
    await boxes[1].trigger("change");
    expect(api.updateTask).toHaveBeenCalledWith(7, 1, { status: "done" });
    expect(boxes[2].attributes("disabled")).toBeDefined();
    expect(w.findAll(".task-edit-button")).toHaveLength(2);
  });

  it("edits a personal task, including its status (Done back to In progress)", async () => {
    vi.mocked(api.listMyTasks).mockResolvedValue([personal({ id: 4, title: "call bank", status: "done", priority: 1, due_date: "2030-01-05" })]);
    const w = mount(TasksView, { global: { stubs: { RouterLink: { template: "<a><slot /></a>" } } } });
    await flushPromises();
    await w.find("select[name=status]").setValue("done");
    await flushPromises();
    await w.find(".task-edit-button").trigger("click");
    expect((w.find("select[name=edit-status]").element as HTMLSelectElement).value).toBe("done");
    expect((w.find("input[name=edit-due]").element as HTMLInputElement).value).toBe("2030-01-05");
    await w.find("select[name=edit-status]").setValue("in_progress");
    await w.find("input[name=edit-title]").setValue("call the bank");
    await w.find("textarea[name=edit-text]").setValue("ask about the card");
    await w.find("form.task-edit").trigger("submit");
    await flushPromises();
    expect(api.updatePersonalTask).toHaveBeenCalledWith(4, { title: "call the bank", description: "ask about the card", status: "in_progress", priority: 1, due_date: "2030-01-05" });
    expect(w.find("form.task-edit").exists()).toBe(false);
  });

  it("moves a personal task into a project when one is chosen (not into one where the user is a viewer)", async () => {
    const w = await mounted();
    await w.find(".personal-task .task-edit-button").trigger("click");
    expect(w.findAll("select[name=edit-project] option").map((o) => o.text())).toEqual(["None (personal)", "Apollo"]);
    await w.find("select[name=edit-project]").setValue(7);
    await w.find("form.task-edit").trigger("submit");
    await flushPromises();
    expect(vi.mocked(api.updatePersonalTask).mock.calls[0][1]).toMatchObject({ project_id: 7, title: "call bank" });
  });

  it("edits a project task through the project API, with no project to move to", async () => {
    const w = await mounted();
    await w.find(".project-task .task-edit-button").trigger("click");
    expect(w.find("select[name=edit-project]").exists()).toBe(false);
    await w.find("select[name=edit-status]").setValue("in_progress");
    await w.find("form.task-edit").trigger("submit");
    await flushPromises();
    expect(api.updateTask).toHaveBeenCalledWith(7, 1, expect.objectContaining({ status: "in_progress", title: "ship it" }));
  });

  it("cancels an edit, refuses a blank title and keeps the form on a failure", async () => {
    const w = await mounted();
    await w.find(".task-edit-button").trigger("click");
    await w.find("input[name=edit-title]").setValue("  ");
    await w.find("form.task-edit").trigger("submit");
    expect(api.updatePersonalTask).not.toHaveBeenCalled();
    await w.find(".task-cancel").trigger("click");
    expect(w.find("form.task-edit").exists()).toBe(false);
    vi.mocked(api.updatePersonalTask).mockRejectedValue(new Error("down"));
    await w.find(".task-edit-button").trigger("click");
    await w.find("form.task-edit").trigger("submit");
    await flushPromises();
    expect(w.find("[role=alert]").text()).toContain("Could not save the task");
    expect(w.find("form.task-edit").exists()).toBe(true);
  });

  it("deletes only personal tasks", async () => {
    const w = await mounted();
    expect(w.findAll(".task-delete")).toHaveLength(1);
    await w.find(".task-delete").trigger("click");
    expect(api.deletePersonalTask).toHaveBeenCalledWith(4);
  });

  it("searches by words, place, status, tag and assignment, and shows finished tasks when the status is Done", async () => {
    const w = await mounted();
    await w.find("input[name=q]").setValue("bank");
    await w.find("form[role=search]").trigger("submit");
    expect(api.listMyTasks).toHaveBeenLastCalledWith({ assignedToMe: false, personal: false, projectId: null, status: "", q: "bank", tag: "" });
    await w.find("select[name=scope]").setValue("personal");
    expect(api.listMyTasks).toHaveBeenLastCalledWith(expect.objectContaining({ personal: true, projectId: null }));
    expect(w.find("select[name=tag]").exists()).toBe(false);
    await w.find("select[name=scope]").setValue(7);
    await flushPromises();
    expect(search.listTags).toHaveBeenCalledWith(7);
    await w.find("select[name=tag]").setValue("docs");
    expect(api.listMyTasks).toHaveBeenLastCalledWith(expect.objectContaining({ personal: false, projectId: 7, tag: "docs" }));
    await w.find("input[name=mine]").setValue(true);
    expect(api.listMyTasks).toHaveBeenLastCalledWith(expect.objectContaining({ assignedToMe: true }));
    await w.find("select[name=status]").setValue("done");
    await flushPromises();
    expect(api.listMyTasks).toHaveBeenLastCalledWith(expect.objectContaining({ status: "done" }));
    expect(titles(w)).toContain("old");
  });

  it("says when the backend cannot be reached", async () => {
    vi.mocked(api.listMyTasks).mockRejectedValue(new Error("down"));
    expect((await mounted()).find("[role=alert]").text()).toContain("Could not load tasks");
  });
});
