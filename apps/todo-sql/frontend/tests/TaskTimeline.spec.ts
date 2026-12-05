// Node verification: task_timeline
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import TaskTimeline from "../src/components/TaskTimeline.vue";
import { task } from "./factory";

const milestones = [{ id: 1, project_id: 7, name: "Beta", due_date: "2999-03-10", task_count: 2, done_count: 1 }];
const tasks = [
  task({ id: 1, title: "late", due_date: "2999-04-01" }),
  task({ id: 2, title: "early", due_date: "2999-03-10", depends_on: [1], blocked: true }),
  task({ id: 3, title: "someday" }),
  task({ id: 4, title: "finished", status: "done" }),
  task({ id: 5, title: "old", status: "done", due_date: "2999-03-02" }),
];
const mounted = () => mount(TaskTimeline, { props: { tasks, milestones } });

describe("TaskTimeline", () => {
  it("groups by month, oldest first, undated last, leaving out finished tasks with no date", () => {
    const w = mounted();
    expect(w.findAll(".timeline-month").map((h) => h.text())).toEqual(["2999-03", "2999-04", "No date"]);
    expect(w.text()).not.toContain("finished");
  });

  it("puts a milestone before the tasks due the same day", () => {
    const march = mounted().findAll(".timeline-group")[0].findAll(".timeline-item");
    expect(march.map((i) => i.find(".task-title").text())).toEqual(["old", "Beta", "early"]);
    expect(march[1].classes()).toContain("timeline-milestone");
    expect(march[1].text()).toContain("1 of 2 done");
  });

  it("names what blocks a task", () => {
    expect(mounted().text()).toContain("Blocked by late");
  });

  it("marks an unfinished milestone past its date as overdue", () => {
    const w = mount(TaskTimeline, { props: { tasks: [], milestones: [{ ...milestones[0], due_date: "2000-01-01" }] } });
    expect(w.find(".overdue").exists()).toBe(true);
  });

  it("opens a task but not a milestone", async () => {
    const w = mounted();
    await w.findAll("button.task-open")[0].trigger("click");
    expect(w.emitted("open")).toEqual([[5]]);
    expect(w.findAll("button.task-open")).toHaveLength(4);
  });

  it("says so when empty", () => {
    expect(mount(TaskTimeline, { props: { tasks: [], milestones: [] } }).text()).toContain("Nothing to show yet.");
  });
});
