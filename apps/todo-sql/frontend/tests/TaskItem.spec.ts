// Node verification: task_item
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import TaskItem from "../src/components/TaskItem.vue";
import { task } from "./factory";

describe("TaskItem", () => {
  it("renders title", () => {
    expect(mount(TaskItem, { props: { task: task() } }).text()).toContain("buy milk");
  });

  it.each([["backlog", false], ["in_progress", false], ["done", true]] as const)(
    "%s: checkbox and completed class follow the status",
    (status, done) => {
      const w = mount(TaskItem, { props: { task: task({ status }) } });
      expect((w.find("input").element as HTMLInputElement).checked).toBe(done);
      expect(w.find(".task-title").classes().includes("completed")).toBe(done);
    },
  );

  it("emits toggle, open and delete with the id", async () => {
    const w = mount(TaskItem, { props: { task: task({ id: 4 }) } });
    await w.find("input").trigger("change");
    await w.find("button.task-open").trigger("click");
    await w.find("button.button-ghost").trigger("click");
    expect(w.emitted()).toMatchObject({ toggle: [[4]], open: [[4]], delete: [[4]] });
  });

  it("read only: checkbox disabled, no delete button, still opens", () => {
    const w = mount(TaskItem, { props: { task: task(), readonly: true } });
    expect(w.find("input").attributes("disabled")).toBeDefined();
    expect(w.findAll("button").map((b) => b.classes().join())).toEqual(["task-open"]);
  });
});
