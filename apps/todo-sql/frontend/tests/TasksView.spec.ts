// Node verification: tasks_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as projects from "../src/projectsApi";
import * as api from "../src/tasksApi";
import TasksView from "../src/views/TasksView.vue";
import { task } from "./factory";

vi.mock("../src/projectsApi", async (original) => ({ ...(await original<object>()), listProjects: vi.fn() }));
vi.mock("../src/tasksApi", async (original) => ({
  ...(await original<object>()), listMyTasks: vi.fn(), updateTask: vi.fn(), createPersonalTask: vi.fn(), updatePersonalTask: vi.fn(), deletePersonalTask: vi.fn(),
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
  it("lists personal and project tasks in one list, without the finished ones", async () => {
    const w = await mounted();
    expect(titles(w)).toEqual(["call bank", "ship it", "peek"]);
    expect(w.find(".personal-task .task-project").text()).toBe("Personal");
    expect(w.find(".project-task .task-project").text()).toBe("Apollo");
    expect(api.listMyTasks).toHaveBeenCalledWith({ assignedToMe: true, personal: false, status: "" });
  });

  it("adds a personal task", async () => {
    const w = await mounted();
    await w.find("input[name=quick-title]").setValue("  buy stamps ");
    await w.find("form.quick-add").trigger("submit");
    await flushPromises();
    expect(api.createPersonalTask).toHaveBeenCalledWith({ title: "buy stamps" });
    expect((w.find("input[name=quick-title]").element as HTMLInputElement).value).toBe("");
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
    await w.find("input[name=show-done]").setValue(true);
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

  it("filters by scope and status, and shows finished tasks on request", async () => {
    const w = await mounted();
    await w.find("select[name=scope]").setValue("personal");
    expect(api.listMyTasks).toHaveBeenLastCalledWith({ assignedToMe: false, personal: true, status: "" });
    await w.find("select[name=status]").setValue("done");
    expect(api.listMyTasks).toHaveBeenLastCalledWith({ assignedToMe: false, personal: true, status: "done" });
    await flushPromises();
    expect(titles(w)).toContain("old");
  });

  it("says when the backend cannot be reached", async () => {
    vi.mocked(api.listMyTasks).mockRejectedValue(new Error("down"));
    expect((await mounted()).find("[role=alert]").text()).toContain("Could not load tasks");
  });
});
