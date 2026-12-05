// Node verification: project_view
// Edge verification: actions follow the member's role
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import MembersPanel from "../src/components/MembersPanel.vue";
import ActivityPanel from "../src/components/ActivityPanel.vue";
import MilestonesPanel from "../src/components/MilestonesPanel.vue";
import ReportPanel from "../src/components/ReportPanel.vue";
import TasksPanel from "../src/components/TasksPanel.vue";
import { ApiError } from "../src/http";
import * as api from "../src/projectsApi";
import type { Role } from "../src/projectsApi";
import ProjectView from "../src/views/ProjectView.vue";

vi.mock("../src/projectsApi", async (original) => ({
  ...(await original<object>()),
  getProject: vi.fn(),
  updateProject: vi.fn(),
  deleteProject: vi.fn(),
}));

const project = (role: Role) => ({ id: 4, name: "Apollo", description: "to the moon", status: "active" as const,
  start_date: null, due_date: null, role, task_count: 0, open_task_count: 0 });

beforeEach(() => vi.clearAllMocks());

async function mounted() {
  const page = { template: "<p />" };
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: "/projects", name: "projects", component: page }, { path: "/projects/:id", name: "project", component: page }],
  });
  await router.push("/projects/4");
  const w = mount(ProjectView, { props: { projectId: 4 }, global: { plugins: [router], stubs: { TasksPanel: true, MembersPanel: true, MilestonesPanel: true, ReportPanel: true, ActivityPanel: true } } });
  await flushPromises();
  return { w, router };
}

describe("ProjectView", () => {
  it.each([["viewer", false, false, true], ["member", false, false, false],
           ["manager", true, false, false], ["owner", true, true, false]] as const)(
    "%s: edit %s, delete %s, read-only tasks %s",
    async (role, edit, remove, readonly) => {
      vi.mocked(api.getProject).mockResolvedValue(project(role));
      const { w } = await mounted();
      expect(w.text()).toContain("to the moon");
      expect(w.find("button.edit-project").exists()).toBe(edit);
      expect(w.find("button.delete-project").exists()).toBe(remove);
      expect(w.findComponent(TasksPanel).props()).toMatchObject({ projectId: 4, readonly });
      expect(w.findComponent(MembersPanel).props()).toMatchObject({ projectId: 4, role });
    },
  );

  it("tells the tasks when the members change", async () => {
    vi.mocked(api.getProject).mockResolvedValue(project("owner"));
    const { w } = await mounted();
    w.findComponent(MembersPanel).vm.$emit("updated");
    await w.vm.$nextTick();
    expect(w.findComponent(TasksPanel).props("revision")).toBe(1);
  });

  it("tells the tasks when milestones change", async () => {
    vi.mocked(api.getProject).mockResolvedValue(project("owner"));
    const { w } = await mounted();
    w.findComponent(MilestonesPanel).vm.$emit("changed");
    await w.vm.$nextTick();
    expect(w.findComponent(TasksPanel).props("revision")).toBe(1);
    expect(w.findComponent(MilestonesPanel).props("role")).toBe("owner");
  });

  it("tells the milestones when tasks change", async () => {
    vi.mocked(api.getProject).mockResolvedValue(project("owner"));
    const { w } = await mounted();
    w.findComponent(TasksPanel).vm.$emit("changed");
    await w.vm.$nextTick();
    expect(w.findComponent(MilestonesPanel).props("revision")).toBe(1);
    expect(w.findComponent(ReportPanel).props("revision")).toBe(1);
    expect(w.findComponent(ActivityPanel).props("revision")).toBeGreaterThanOrEqual(1);
  });

  it("saves an edit", async () => {
    vi.mocked(api.getProject).mockResolvedValue(project("owner"));
    vi.mocked(api.updateProject).mockResolvedValue({ ...project("owner"), name: "Artemis" });
    const { w } = await mounted();
    await w.find("button.edit-project").trigger("click");
    await w.find("input[name=name]").setValue("Artemis");
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(api.updateProject).toHaveBeenCalledWith(4, expect.objectContaining({ name: "Artemis" }));
    expect(w.find("h1").text()).toBe("Artemis");
  });

  it("deletes only after confirming", async () => {
    vi.mocked(api.getProject).mockResolvedValue(project("owner"));
    vi.mocked(api.deleteProject).mockResolvedValue(undefined);
    const { w, router } = await mounted();
    await w.find("button.delete-project").trigger("click");
    expect(api.deleteProject).not.toHaveBeenCalled();
    await w.find("button.confirm-delete").trigger("click");
    await flushPromises();
    expect(api.deleteProject).toHaveBeenCalledWith(4);
    expect(router.currentRoute.value.name).toBe("projects");
  });

  it("says when the project is not there", async () => {
    vi.mocked(api.getProject).mockRejectedValue(new ApiError(404, "x"));
    const { w } = await mounted();
    expect(w.find("[role=alert]").text()).toBe("Project not found.");
    expect(w.findComponent(TasksPanel).exists()).toBe(false);
  });
});
