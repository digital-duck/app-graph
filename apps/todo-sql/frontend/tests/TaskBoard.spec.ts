// Node verification: task_board
// Edge verification: a card moves by its select or by dragging
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import TaskBoard from "../src/components/TaskBoard.vue";
import { task } from "./factory";

const tasks = [
  task({ id: 1, title: "low", priority: 3 }),
  task({ id: 2, title: "urgent", priority: 1 }),
  task({ id: 3, title: "doing", status: "in_progress" }),
];
const column = (w: ReturnType<typeof mount>, status: string) => w.find(`[data-status=${status}]`);

describe("TaskBoard", () => {
  it("puts each task in its column, high priority first", () => {
    const w = mount(TaskBoard, { props: { tasks } });
    expect(column(w, "backlog").findAll(".task-title").map((t) => t.text())).toEqual(["urgent", "low"]);
    expect(column(w, "in_progress").text()).toContain("doing");
    expect(column(w, "done").findAll(".card")).toHaveLength(0);
    expect(column(w, "backlog").find(".board-count").text()).toBe("2");
  });

  it("moves a card with its select", async () => {
    const w = mount(TaskBoard, { props: { tasks } });
    await column(w, "in_progress").find("select").setValue("done");
    expect(w.emitted("move")).toEqual([[3, "done"]]);
  });

  it("moves a card by dragging, and ignores a drop on its own column", async () => {
    const w = mount(TaskBoard, { props: { tasks } });
    await column(w, "in_progress").find(".card").trigger("dragstart");
    await column(w, "in_progress").trigger("drop");
    await column(w, "in_progress").find(".card").trigger("dragstart");
    await column(w, "backlog").trigger("drop");
    expect(w.emitted("move")).toEqual([[3, "backlog"]]);
  });

  it("gives the drag some data, which Firefox needs to start it", async () => {
    const setData = vi.fn();
    const w = mount(TaskBoard, { props: { tasks } });
    await column(w, "in_progress").find(".card").trigger("dragstart", { dataTransfer: { setData } });
    expect(setData).toHaveBeenCalledWith("text/plain", "3");
  });

  it("read only: no selects, nothing draggable, cards still open", async () => {
    const w = mount(TaskBoard, { props: { tasks, readonly: true } });
    expect(w.findAll("select")).toHaveLength(0);
    expect(w.find(".card").attributes("draggable")).toBe("false");
    await column(w, "in_progress").find("button.task-open").trigger("click");
    expect(w.emitted("open")).toEqual([[3]]);
  });
});
