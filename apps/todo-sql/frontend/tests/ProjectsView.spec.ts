// Node verification: projects_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import * as api from "../src/projectsApi";
import * as reports from "../src/reportsApi";
import ProjectsView from "../src/views/ProjectsView.vue";

vi.mock("../src/reportsApi", () => ({ getProjectsProgress: vi.fn(), getProjectReport: vi.fn() }));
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
  vi.mocked(reports.getProjectsProgress).mockResolvedValue([
    { project_id: 4, name: "Apollo", status: "active", total: 4, done: 1, overdue: 2, percent_done: 25 },
    { project_id: 6, name: "Gemini", status: "planned", total: 0, done: 0, overdue: 0, percent_done: 0 },
  ]);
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
  it("the search form has the words box, the Search button below it, and the filters below the button", async () => {
    const { w } = await mounted();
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
    expect(filters.find("select[name=status]").exists()).toBe(true);
    expect(filters.find("select[name=role]").exists()).toBe(true);
    expect(filters.find("input[name=overdue]").exists()).toBe(true);
  });

  it("the add button starts with a + and the search button with a magnifier, both decorative, with their plain names kept", async () => {
    const { w } = await mounted();
    const add = w.find("button.new-project");
    expect(add.find("span.btn-icon").text()).toBe("+");
    expect(add.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(add.find("span.btn-label").text()).toBe("New project");
    const search = w.find("form button[type=submit].button-primary");
    expect(search.find("span.btn-icon").text()).toBe("🔍");
    expect(search.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(search.find("span.btn-label").text()).toBe("Search");
  });

  it("lists projects with their counts and links", async () => {
    const { w } = await mounted();
    expect(w.text()).toContain("2 open of 3 tasks");
    expect(w.text()).toContain("due 2026-12-31");
    expect(w.find("a.project-link").attributes("href")).toBe("/projects/4");
  });

  it("shows each project's progress and can keep only those with overdue tasks", async () => {
    const gemini = { ...apollo, id: 6, name: "Gemini" };
    vi.mocked(api.listProjects).mockResolvedValue([apollo, gemini]);
    const { w } = await mounted();
    const first = w.findAll("li.row")[0];
    expect(first.find("progress").attributes("value")).toBe("25");
    expect(first.text()).toContain("1 of 4 done");
    expect(first.find(".report-overdue-badge").text()).toBe("2 overdue");
    expect(w.findAll("li.row")[1].find(".report-overdue-badge").exists()).toBe(false);
    await w.find("input[name=overdue]").setValue(true);
    expect(w.findAll("a.project-link").map((a) => a.text())).toEqual(["Apollo"]);
  });

  it("still lists the projects when the progress cannot be read", async () => {
    vi.mocked(reports.getProjectsProgress).mockRejectedValue(new Error("down"));
    const { w } = await mounted();
    expect(w.find("a.project-link").text()).toBe("Apollo");
    expect(w.find("progress").exists()).toBe(false);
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

  it("filters by words, status and role as they change, and counts the projects", async () => {
    const gemini = { ...apollo, id: 6, name: "Gemini", description: "capsule", status: "planned" as const, role: "viewer" as const };
    vi.mocked(api.listProjects).mockResolvedValue([apollo, gemini]);
    const { w } = await mounted();
    expect(w.find(".project-count").text()).toBe("2 projects");
    await w.find("input[name=q]").setValue("CAPS");
    expect(w.findAll("a.project-link").map((a) => a.text())).toEqual(["Gemini"]);
    expect(w.find(".project-count").text()).toBe("1 project");
    await w.find("input[name=q]").setValue("");
    await w.find("select[name=status]").setValue("active");
    expect(w.findAll("a.project-link").map((a) => a.text())).toEqual(["Apollo"]);
    await w.find("select[name=status]").setValue("");
    await w.find("select[name=role]").setValue("viewer");
    expect(w.findAll("a.project-link").map((a) => a.text())).toEqual(["Gemini"]);
    await w.find("select[name=role]").setValue("owner");
    await w.find("input[name=q]").setValue("zzz");
    expect(w.text()).toContain("No projects match.");
  });

  it("shows an error when loading fails", async () => {
    vi.mocked(api.listProjects).mockRejectedValue(new Error("down"));
    const { w } = await mounted();
    expect(w.find("[role=alert]").text()).toContain("Could not load projects");
    expect(w.text()).not.toContain("No projects yet");
  });
});
