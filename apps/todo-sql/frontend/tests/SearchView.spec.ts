// Node verification: search_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import * as auth from "../src/authApi";
import * as projects from "../src/projectsApi";
import * as api from "../src/searchApi";
import SearchView from "../src/views/SearchView.vue";
import { task } from "./factory";

vi.mock("../src/searchApi", () => ({ searchTasks: vi.fn(), listTags: vi.fn() }));
vi.mock("../src/projectsApi", async (original) => ({ ...(await original<object>()), listProjects: vi.fn() }));
vi.mock("../src/authApi", async (original) => ({ ...(await original<object>()), fetchCurrentUser: vi.fn() }));

const hit = (id: number, title: string) => ({ ...task({ id, title, tags: ["bug"] }), project_name: "Apollo" });
const project = { id: 7, name: "Apollo", description: "", status: "active", start_date: null, due_date: null, role: "owner", task_count: 1, open_task_count: 1 };

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.searchTasks).mockResolvedValue({ total: 2, items: [hit(1, "buy milk"), hit(2, "fix login")] });
  vi.mocked(api.listTags).mockResolvedValue(["bug", "ui"]);
  vi.mocked(projects.listProjects).mockResolvedValue([project] as never);
  vi.mocked(auth.fetchCurrentUser).mockResolvedValue({ id: 5, email: "a@b.co", is_admin: false, deleted: false });
});

async function mounted() {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: "/projects/:id", name: "project", component: { template: "<p/>" } }] });
  const w = mount(SearchView, { global: { plugins: [router] } });
  await flushPromises();
  return w;
}
const lastQuery = () => vi.mocked(api.searchTasks).mock.calls.at(-1)![0];

describe("SearchView", () => {
  it("shows recent tasks at first, each linking to its project", async () => {
    const w = await mounted();
    expect(lastQuery()).toMatchObject({ q: "", projectId: null, offset: 0 });
    expect(w.find(".search-count").text()).toBe("1–2 of 2");
    expect(w.findAll(".search-hit")).toHaveLength(2);
    expect(w.find(".search-hit a").attributes("href")).toBe("/projects/7");
    expect(w.find(".search-hit").text()).toContain("Apollo");
    expect(w.find(".search-hit .tag").text()).toBe("bug");
  });

  it("searches with the words and filters, and starts again from the first page", async () => {
    const w = await mounted();
    await w.find("input[name=q]").setValue("milk");
    await w.find("select[name=status]").setValue("done");
    await w.find("input[name=mine]").setValue(true);
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(lastQuery()).toMatchObject({ q: "milk", status: "done", assigneeId: 5, offset: 0 });
  });

  it("offers the tags of the chosen project only", async () => {
    const w = await mounted();
    expect(w.find("select[name=tag]").exists()).toBe(false);
    await w.find("select[name=project]").setValue(7);
    await flushPromises();
    expect(api.listTags).toHaveBeenCalledWith(7);
    await w.find("select[name=tag]").setValue("ui");
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(lastQuery()).toMatchObject({ projectId: 7, tag: "ui" });
    await w.find("select[name=project] option").setValue();
    await flushPromises();
    expect(w.find("select[name=tag]").exists()).toBe(false);
  });

  it("pages", async () => {
    vi.mocked(api.searchTasks).mockResolvedValue({ total: 45, items: [hit(1, "a")] });
    const w = await mounted();
    expect(w.find(".search-prev").attributes("disabled")).toBeDefined();
    await w.find(".search-next").trigger("click");
    await flushPromises();
    expect(lastQuery()).toMatchObject({ offset: 20 });
    await w.find(".search-next").trigger("click");
    await flushPromises();
    expect(w.find(".search-next").attributes("disabled")).toBeDefined();
    await w.find(".search-prev").trigger("click");
    await flushPromises();
    expect(lastQuery()).toMatchObject({ offset: 20 });
  });

  it("says when nothing matches, and when the search fails", async () => {
    vi.mocked(api.searchTasks).mockResolvedValue({ total: 0, items: [] });
    expect((await mounted()).text()).toContain("No tasks match.");
    vi.mocked(api.searchTasks).mockRejectedValue(new Error("down"));
    expect((await mounted()).find("[role=alert]").text()).toContain("Could not search");
  });
});
