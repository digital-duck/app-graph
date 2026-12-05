// Node verification: projects_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import * as api from "../src/projectsApi";
import ProjectsView from "../src/views/ProjectsView.vue";

vi.mock("../src/projectsApi", async (original) => ({
  ...(await original<object>()),
  listProjects: vi.fn(),
  createProject: vi.fn(),
}));

const apollo = { id: 4, name: "Apollo", description: "", status: "active" as const, start_date: null,
  due_date: "2026-12-31", role: "owner" as const, task_count: 3, open_task_count: 2 };

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listProjects).mockResolvedValue([apollo]);
  vi.mocked(api.createProject).mockResolvedValue({ ...apollo, id: 5 });
});

async function mounted() {
  const page = { template: "<p />" };
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: "/projects", name: "projects", component: page }, { path: "/projects/:id", name: "project", component: page }],
  });
  await router.push("/projects");
  const w = mount(ProjectsView, { global: { plugins: [router] } });
  await flushPromises();
  return { w, router };
}

describe("ProjectsView", () => {
  it("lists projects with their counts and links", async () => {
    const { w } = await mounted();
    expect(w.text()).toContain("2 open of 3 tasks");
    expect(w.text()).toContain("due 2026-12-31");
    expect(w.find("a.project-link").attributes("href")).toBe("/projects/4");
  });

  it("creates a project and opens it", async () => {
    const { w, router } = await mounted();
    await w.find("button.new-project").trigger("click");
    await w.find("input[name=name]").setValue("Gemini");
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(api.createProject).toHaveBeenCalledWith(expect.objectContaining({ name: "Gemini" }));
    expect(router.currentRoute.value.path).toBe("/projects/5");
  });

  it("shows an error when loading fails", async () => {
    vi.mocked(api.listProjects).mockRejectedValue(new Error("down"));
    const { w } = await mounted();
    expect(w.find("[role=alert]").text()).toContain("Could not load projects");
    expect(w.text()).not.toContain("No projects yet");
  });
});
