// Node verification: report_panel
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ReportPanel from "../src/components/ReportPanel.vue";
import * as api from "../src/reportsApi";

vi.mock("../src/reportsApi", () => ({ getProjectReport: vi.fn(), getProjectsProgress: vi.fn() }));

const report = {
  total: 4, percent_done: 25, by_status: { backlog: 2, in_progress: 1, done: 1 }, blocked: 1,
  overdue: [{ id: 1, title: "late", due_date: "2027-03-01", priority: 1, assignee_email: "ada@b.co" }, { id: 2, title: "later", due_date: "2027-03-02", priority: 2, assignee_email: null }],
  workload: [{ assignee_id: 1, email: "ada@b.co", open: 2, done: 0 }, { assignee_id: null, email: null, open: 1, done: 1 }],
  milestones: [{ id: 1, name: "Beta", due_date: "2027-03-01", task_count: 3, done_count: 1, overdue: true }],
  burndown: [{ date: "2027-03-01", remaining: 3 }, { date: "2027-03-02", remaining: 2 }], untracked: 2,
};

beforeEach(() => { vi.clearAllMocks(); vi.mocked(api.getProjectReport).mockResolvedValue(report); });

async function mounted(props = {}) {
  const w = mount(ReportPanel, { props: { projectId: 7, ...props } });
  await flushPromises();
  return w;
}

describe("ReportPanel", () => {
  it("shows progress and the counts", async () => {
    const w = await mounted();
    expect(api.getProjectReport).toHaveBeenCalledWith(7);
    expect(w.find(".report-percent").text()).toBe("25% done");
    expect(w.find("progress").attributes("value")).toBe("25");
    expect(w.findAll(".report-count").map((c) => c.text())).toEqual(["2 Backlog", "1 In progress", "1 Done", "1 Blocked", "2 Overdue"]);
  });

  it("lists overdue tasks with who has them", async () => {
    const w = await mounted();
    const rows = w.findAll(".report-overdue .row");
    expect(rows.map((r) => r.find(".row-main").text())).toEqual(["late · ada@b.co", "later · unassigned"]);
    expect(rows.map((r) => r.find(".overdue").text())).toEqual(["Overdue 2027-03-01", "Overdue 2027-03-02"]);
  });

  it("lists the workload and the milestones", async () => {
    const w = await mounted();
    const people = w.findAll(".report-workload .row");
    expect(people.map((r) => r.find(".row-main").text())).toEqual(["ada@b.co", "Unassigned"]);
    expect(people.map((r) => r.find(".muted").text())).toEqual(["2 open · 0 done", "1 open · 1 done"]);
    const milestone = w.find(".report-milestones .row");
    expect(milestone.find(".row-main").text()).toBe("Beta · due 2027-03-01");
    expect(milestone.find(".overdue").text()).toBe("Overdue");
    expect(milestone.text()).toContain("1 of 3 done");
  });

  it("draws the burndown and says what was left out of it", async () => {
    const w = await mounted();
    expect(w.find("polyline").exists()).toBe(true);
    expect(w.find(".report-untracked").text()).toBe("2 finished tasks from before finish times were recorded are left out.");
  });

  it("leaves out sections with nothing in them", async () => {
    vi.mocked(api.getProjectReport).mockResolvedValue({ ...report, overdue: [], workload: [], milestones: [], untracked: 1 });
    const w = await mounted();
    expect(w.find(".report-overdue").exists() || w.find(".report-workload").exists() || w.find(".report-milestones").exists()).toBe(false);
    expect(w.find(".report-untracked").text()).toContain("1 finished task from before");
  });

  it("an empty project has nothing to report", async () => {
    vi.mocked(api.getProjectReport).mockResolvedValue({ ...report, total: 0 });
    expect((await mounted()).text()).toContain("Nothing to report yet.");
  });

  it("reloads when the tasks change, and explains a failure", async () => {
    const w = await mounted({ revision: 0 });
    await w.setProps({ revision: 1 });
    await flushPromises();
    expect(api.getProjectReport).toHaveBeenCalledTimes(2);
    vi.mocked(api.getProjectReport).mockRejectedValue(new Error("x"));
    expect((await mounted()).find("[role=alert]").text()).toBe("Could not load the report.");
  });
});
