// Node verification: activity_panel
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/activityApi";
import ActivityPanel from "../src/components/ActivityPanel.vue";

vi.mock("../src/activityApi", () => ({ listActivity: vi.fn() }));

const entry = (id: number, summary: string) => ({ id, actor_email: "a@b.co", subject: "task", action: "added" as const, summary, created_at: "2027-03-01 09:00:00" });

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listActivity).mockResolvedValue({ items: [entry(5, 'added the task "b"'), entry(4, 'added the task "a"')], more: false });
});

async function mounted(props = {}) {
  const w = mount(ActivityPanel, { props: { projectId: 7, ...props } });
  await flushPromises();
  return w;
}
const what = (w: Awaited<ReturnType<typeof mounted>>) => w.findAll(".activity-what").map((e) => e.text());

describe("ActivityPanel", () => {
  it("lists who changed what", async () => {
    const w = await mounted();
    expect(api.listActivity).toHaveBeenCalledWith(7);
    expect(what(w)).toEqual(['added the task "b"', 'added the task "a"']);
    expect(w.find(".activity-who").text()).toBe("a@b.co");
    expect(w.find(".activity-older").exists()).toBe(false);
  });

  it("fetches older entries", async () => {
    vi.mocked(api.listActivity).mockResolvedValueOnce({ items: [entry(5, "five")], more: true }).mockResolvedValueOnce({ items: [entry(2, "two")], more: false });
    const w = await mounted();
    await w.find(".activity-older").trigger("click");
    await flushPromises();
    expect(api.listActivity).toHaveBeenLastCalledWith(7, 5);
    expect(what(w)).toEqual(["five", "two"]);
    expect(w.find(".activity-older").exists()).toBe(false);
  });

  it("reloads when the project changes and on request", async () => {
    const w = await mounted({ revision: 0 });
    await w.setProps({ revision: 1 });
    await w.find(".activity-refresh").trigger("click");
    await flushPromises();
    expect(api.listActivity).toHaveBeenCalledTimes(3);
  });

  it("says so when there is nothing, and when loading fails", async () => {
    vi.mocked(api.listActivity).mockResolvedValue({ items: [], more: false });
    expect((await mounted()).find(".empty").text()).toBe("No changes recorded yet.");
    vi.mocked(api.listActivity).mockRejectedValue(new Error("x"));
    const w = await mounted();
    expect(w.find("[role=alert]").text()).toBe("Could not load the history.");
    expect(w.find(".empty").exists()).toBe(false);
  });
});
