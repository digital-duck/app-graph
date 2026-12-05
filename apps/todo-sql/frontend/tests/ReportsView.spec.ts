// Node verification: reports_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import * as api from "../src/reportsApi";
import ReportsView from "../src/views/ReportsView.vue";

vi.mock("../src/reportsApi", () => ({ getProjectReport: vi.fn(), getProjectsProgress: vi.fn() }));

const rows = [
  { project_id: 1, name: "Apollo", status: "active", total: 4, done: 1, overdue: 2, percent_done: 25 },
  { project_id: 2, name: "Gemini", status: "done", total: 0, done: 0, overdue: 0, percent_done: 0 },
];

beforeEach(() => { vi.clearAllMocks(); vi.mocked(api.getProjectsProgress).mockResolvedValue(rows); });

async function mounted() {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: "/projects/:id", name: "project", component: { template: "<p/>" } }] });
  const w = mount(ReportsView, { global: { plugins: [router] } });
  await flushPromises();
  return w;
}

describe("ReportsView", () => {
  it("shows each project's progress, linking to it", async () => {
    const w = await mounted();
    const [first, second] = w.findAll(".report-project");
    expect(first.find("a").attributes("href")).toBe("/projects/1");
    expect(first.text()).toContain("Active");
    expect(first.find("progress").attributes("value")).toBe("25");
    expect(first.find(".report-done").text()).toBe("1 of 4 done");
    expect(first.find(".report-overdue-badge").text()).toBe("2 overdue");
    expect(second.find(".report-overdue-badge").exists()).toBe(false);
    expect(second.text()).toContain("Done");
  });

  it("says so without projects, and when loading fails", async () => {
    vi.mocked(api.getProjectsProgress).mockResolvedValue([]);
    expect((await mounted()).text()).toContain("No projects yet.");
    vi.mocked(api.getProjectsProgress).mockRejectedValue(new Error("x"));
    const w = await mounted();
    expect(w.find("[role=alert]").text()).toContain("Could not load the reports");
    expect(w.text()).not.toContain("No projects yet.");
  });
});
