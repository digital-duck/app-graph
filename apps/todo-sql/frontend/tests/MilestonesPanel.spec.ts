// Node verification: milestones_panel
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import MilestonesPanel from "../src/components/MilestonesPanel.vue";
import * as api from "../src/milestonesApi";

vi.mock("../src/milestonesApi", () => ({ listMilestones: vi.fn(), createMilestone: vi.fn(), deleteMilestone: vi.fn(), updateMilestone: vi.fn() }));

const beta = { id: 1, project_id: 7, name: "Beta", due_date: "2027-03-01", task_count: 3, done_count: 1 };

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listMilestones).mockResolvedValue([beta]);
  vi.mocked(api.createMilestone).mockResolvedValue(beta);
  vi.mocked(api.deleteMilestone).mockResolvedValue(undefined);
});

async function mounted(role = "owner") {
  const w = mount(MilestonesPanel, { props: { projectId: 7, role: role as "owner" } });
  await flushPromises();
  return w;
}

describe("MilestonesPanel", () => {
  it("lists milestones with progress and due date", async () => {
    const w = await mounted();
    expect(api.listMilestones).toHaveBeenCalledWith(7);
    expect(w.find(".milestone-progress").text()).toBe("1 of 3 done · due 2027-03-01");
  });

  it("shows the empty state and a load failure", async () => {
    vi.mocked(api.listMilestones).mockResolvedValue([]);
    expect((await mounted()).text()).toContain("No milestones yet.");
    vi.mocked(api.listMilestones).mockRejectedValue(new Error("x"));
    expect((await mounted()).find("[role=alert]").text()).toBe("Could not load milestones.");
  });

  it("adds, reloads and announces the change", async () => {
    const w = await mounted();
    await w.find("button[type=submit]").trigger("submit");
    expect(api.createMilestone).not.toHaveBeenCalled();
    await w.find("input[name=name]").setValue(" Gamma ");
    await w.find("input[name=due_date]").setValue("2027-06-01");
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(api.createMilestone).toHaveBeenCalledWith(7, { name: "Gamma", due_date: "2027-06-01" });
    expect(w.emitted("changed")).toHaveLength(1);
  });

  it("reloads when the tasks change", async () => {
    const w = await mounted();
    await w.setProps({ revision: 1 });
    await flushPromises();
    expect(api.listMilestones).toHaveBeenCalledTimes(2);
  });

  it("deletes and announces the change", async () => {
    const w = await mounted("manager");
    await w.find("button[aria-label='Delete Beta']").trigger("click");
    await flushPromises();
    expect(api.deleteMilestone).toHaveBeenCalledWith(7, 1);
    expect(w.text()).toContain("No milestones yet.");
    expect(w.emitted("changed")).toHaveLength(1);
  });

  it.each(["member", "viewer"])("%s: no form and no delete", async (role) => {
    const w = await mounted(role);
    expect(w.find("form").exists()).toBe(false);
    expect(w.find("button").exists()).toBe(false);
  });
});
