// Node verification: tasks_panel
// Edge verification: task_api calls fire on user actions; UI re-renders
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import TaskBoard from "../src/components/TaskBoard.vue";
import TaskEditor from "../src/components/TaskEditor.vue";
import CommentThread from "../src/components/CommentThread.vue";
import ContactLinks from "../src/components/ContactLinks.vue";
import TasksPanel from "../src/components/TasksPanel.vue";
import { ApiError } from "../src/http";
import * as projects from "../src/projectsApi";
import * as milestonesApi from "../src/milestonesApi";
import * as api from "../src/tasksApi";
import { task } from "./factory";

vi.mock("../src/tasksApi", async (original) => ({
  ...(await original<object>()),
  getTasks: vi.fn(),
  createTask: vi.fn(),
  updateTask: vi.fn(),
  deleteTask: vi.fn(),
  addDependency: vi.fn(),
  removeDependency: vi.fn(),
}));
vi.mock("../src/milestonesApi", async (original) => ({ ...(await original<object>()), listMilestones: vi.fn() }));
vi.mock("../src/linksApi", async (original) => ({ ...(await original<object>()), listLinks: vi.fn().mockResolvedValue({ can_link: true, items: [], candidates: [] }) }));
vi.mock("../src/commentsApi", async (original) => ({ ...(await original<object>()), listComments: vi.fn().mockResolvedValue({ can_write: true, items: [] }) }));
vi.mock("../src/projectsApi", async (original) => ({ ...(await original<object>()), listMembers: vi.fn() }));

const seeded = [task({ id: 1, title: "buy milk" }), task({ id: 2, title: "walk dog", status: "done" })];

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
  vi.mocked(api.getTasks).mockResolvedValue([...seeded]);
  vi.mocked(api.createTask).mockResolvedValue(task({ id: 3, title: "new" }));
  vi.mocked(api.updateTask).mockResolvedValue(task({ id: 1, title: "buy milk", status: "done" }));
  vi.mocked(api.deleteTask).mockResolvedValue(undefined);
  vi.mocked(milestonesApi.listMilestones).mockResolvedValue([]);
  vi.mocked(projects.listMembers).mockResolvedValue([{ user_id: 1, email: "ada@b.co", role: "owner" }]);
});

async function mounted(props = {}) {
  const w = mount(TasksPanel, { props: { projectId: 7, ...props } });
  await flushPromises();
  return w;
}

describe("TasksPanel", () => {
  it("shows the contacts of the opened task and passes on that something changed", async () => {
    const w = await mounted();
    await w.find("button.task-open").trigger("click");
    expect(w.findComponent(ContactLinks).props("path")).toBe("/projects/7/tasks/1/contacts");
    w.findComponent(ContactLinks).vm.$emit("changed");
    expect(w.emitted("changed")).toHaveLength(1);
  });

  it("shows the comments of the opened task and passes on that something changed", async () => {
    const w = await mounted();
    expect(w.findComponent(CommentThread).exists()).toBe(false);
    await w.find("button.task-open").trigger("click");
    expect(w.findComponent(CommentThread).props("path")).toBe("/projects/7/tasks/1/comments");
    w.findComponent(CommentThread).vm.$emit("changed");
    expect(w.emitted("changed")).toHaveLength(1);
  });

  it("loads the tasks and members of its project", async () => {
    const w = await mounted();
    expect(api.getTasks).toHaveBeenCalledWith(7);
    expect(projects.listMembers).toHaveBeenCalledWith(7);
    expect(w.text()).toContain("1 of 2 remaining");
  });

  it("reloads when the members change", async () => {
    const w = await mounted({ revision: 0 });
    await w.setProps({ revision: 1 });
    await flushPromises();
    expect(api.getTasks).toHaveBeenCalledTimes(2);
  });

  it("shows empty state when there are no tasks", async () => {
    vi.mocked(api.getTasks).mockResolvedValue([]);
    expect((await mounted()).text()).toContain("No tasks yet");
  });

  it("creates a task on submit and ignores a blank one", async () => {
    const w = await mounted();
    await w.find("form").trigger("submit");
    expect(api.createTask).not.toHaveBeenCalled();
    await w.find("#new-task").setValue("new");
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(api.createTask).toHaveBeenCalledWith(7, { title: "new" });
    expect(w.text()).toContain("new");
  });

  it("announces changes to tasks", async () => {
    const w = await mounted();
    await w.find("#new-task").setValue("new");
    await w.find("form").trigger("submit");
    await flushPromises();
    await w.findAll("input[type=checkbox]")[0].trigger("change");
    await w.find("button[aria-label='Delete buy milk']").trigger("click");
    await flushPromises();
    expect(w.emitted("changed")).toHaveLength(3);
  });

  it("refreshes milestone counts after a task changes", async () => {
    const w = await mounted();
    await w.findAll("input[type=checkbox]")[0].trigger("change");
    await flushPromises();
    expect(milestonesApi.listMilestones).toHaveBeenCalledTimes(2);
  });

  it("toggles between done and backlog", async () => {
    const w = await mounted();
    await w.findAll("input[type=checkbox]")[0].trigger("change");
    await w.findAll("input[type=checkbox]")[1].trigger("change");
    expect(api.updateTask).toHaveBeenNthCalledWith(1, 7, 1, { status: "done" });
    expect(api.updateTask).toHaveBeenNthCalledWith(2, 7, 2, { status: "backlog" });
  });

  it("switches to the board, remembers it, and moves a card", async () => {
    const w = await mounted();
    await w.find("button.view-board").trigger("click");
    expect(localStorage.getItem("pm.taskView")).toBe("board");
    w.findComponent(TaskBoard).vm.$emit("move", 1, "in_progress");
    expect(api.updateTask).toHaveBeenCalledWith(7, 1, { status: "in_progress" });
    expect((await mounted()).findComponent(TaskBoard).exists()).toBe(true);
  });

  it("shows the timeline and remembers it", async () => {
    const w = await mounted();
    await w.find("button.view-timeline").trigger("click");
    expect(localStorage.getItem("pm.taskView")).toBe("timeline");
    expect(w.find(".timeline").exists()).toBe(true);
  });

  it("reloads the tasks after a status change, since others may stop being blocked", async () => {
    const w = await mounted();
    await w.findAll("input[type=checkbox]")[0].trigger("change");
    await flushPromises();
    expect(api.getTasks).toHaveBeenCalledTimes(2);
  });

  it("adds and removes a dependency of the open task, and explains a cycle", async () => {
    vi.mocked(api.addDependency).mockResolvedValue(task({ id: 1, title: "buy milk", depends_on: [2] }));
    vi.mocked(api.removeDependency).mockResolvedValue(task({ id: 1, title: "buy milk" }));
    const w = await mounted();
    await w.findAll("button.task-open")[0].trigger("click");
    w.findComponent(TaskEditor).vm.$emit("link", 2);
    await flushPromises();
    expect(api.addDependency).toHaveBeenCalledWith(7, 1, 2);
    w.findComponent(TaskEditor).vm.$emit("unlink", 2);
    await flushPromises();
    expect(api.removeDependency).toHaveBeenCalledWith(7, 1, 2);
    vi.mocked(api.addDependency).mockRejectedValue(new ApiError(409, "x"));
    w.findComponent(TaskEditor).vm.$emit("link", 2);
    await flushPromises();
    expect(w.find("[role=alert]").text()).toContain("cycle");
  });

  it("opens the editor, saves and closes it", async () => {
    const w = await mounted();
    await w.findAll("button.task-open")[0].trigger("click");
    w.findComponent(TaskEditor).vm.$emit("save", { assignee_id: 1 });
    await flushPromises();
    expect(api.updateTask).toHaveBeenCalledWith(7, 1, { assignee_id: 1 });
    expect(w.findComponent(TaskEditor).exists()).toBe(false);
  });

  it("keeps the editor open and explains a refused save", async () => {
    vi.mocked(api.updateTask).mockRejectedValue(new ApiError(422, "x"));
    const w = await mounted();
    await w.findAll("button.task-open")[0].trigger("click");
    w.findComponent(TaskEditor).vm.$emit("save", { assignee_id: 9 });
    await flushPromises();
    expect(w.findComponent(TaskEditor).exists()).toBe(true);
    expect(w.find("[role=alert]").text()).toContain("assignee");
  });

  it("deletes a task", async () => {
    const w = await mounted();
    await w.find("button[aria-label='Delete buy milk']").trigger("click");
    await flushPromises();
    expect(api.deleteTask).toHaveBeenCalledWith(7, 1);
    expect(w.text()).not.toContain("buy milk");
  });

  it("shows an error, not the empty state, when loading fails", async () => {
    vi.mocked(api.getTasks).mockRejectedValue(new Error("down"));
    const w = await mounted();
    expect(w.find("[role=alert]").text()).toContain("Could not load tasks");
    expect(w.text()).not.toContain("No tasks yet");
  });

  it("read only: no form and no delete buttons", async () => {
    const w = await mounted({ readonly: true });
    expect(w.find("form").exists()).toBe(false);
    expect(w.find("button.button-ghost").exists()).toBe(false);
  });
});
