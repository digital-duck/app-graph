// Node verification: task_editor
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import TaskEditor from "../src/components/TaskEditor.vue";
import { task } from "./factory";

const members = [
  { user_id: 1, email: "ada@b.co", role: "owner" as const },
  { user_id: 2, email: "vic@b.co", role: "viewer" as const },
];
const milestones = [{ id: 5, project_id: 7, name: "Beta", due_date: null, task_count: 0, done_count: 0 }];
const others = [task({ id: 1 }), task({ id: 2, title: "paint" }), task({ id: 3, title: "sand" })];
const mounted = (props = {}) => mount(TaskEditor, { props: { task: task(), members, milestones, tasks: others, ...props } });

describe("TaskEditor", () => {
  it("offers only members who can work on tasks", () => {
    expect(mounted().find("select[name=assignee]").findAll("option").map((o) => o.text())).toEqual(["Unassigned", "ada@b.co"]);
  });

  it("keeps a viewer who already holds the task", () => {
    const w = mounted({ task: task({ assignee_id: 2, status: "done" }) });
    expect(w.find("select[name=assignee]").text()).toContain("vic@b.co");
  });

  it("saves only what changed", async () => {
    const w = mounted();
    await w.find("select[name=assignee]").setValue(1);
    await w.find("select[name=priority]").setValue(1);
    await w.find("input[name=due_date]").setValue("2027-03-01");
    await w.find("form").trigger("submit");
    expect(w.emitted("save")).toEqual([[{ assignee_id: 1, priority: 1, due_date: "2027-03-01" }]]);
  });

  it("clears with null", async () => {
    const w = mounted({ task: task({ assignee_id: 1, due_date: "2027-03-01" }) });
    await w.find("select[name=assignee] option").setValue();
    await w.find("input[name=due_date]").setValue("");
    await w.find("form").trigger("submit");
    expect(w.emitted("save")).toEqual([[{ assignee_id: null, due_date: null }]]);
  });

  it("refuses a blank title", async () => {
    const w = mounted();
    await w.find("input[name=title]").setValue("  ");
    await w.find("form").trigger("submit");
    expect(w.emitted("save")).toBeUndefined();
  });

  it("offers milestones, and saves a change of milestone", async () => {
    const w = mounted();
    expect(w.find("select[name=milestone]").findAll("option").map((o) => o.text())).toEqual(["None", "Beta"]);
    await w.find("select[name=milestone]").setValue(5);
    await w.find("form").trigger("submit");
    expect(w.emitted("save")).toEqual([[{ milestone_id: 5 }]]);
  });

  it("lists what the task waits for and offers only the others", async () => {
    const w = mounted({ task: task({ depends_on: [2], blocked: true }) });
    expect(w.find(".dependency-list").text()).toContain("paint");
    expect(w.find("select[name=dependency]").findAll("option").map((o) => o.text())).toEqual(["Choose a task", "sand"]);
    await w.find("select[name=dependency]").setValue(3);
    await w.find("button.dependency-add").trigger("click");
    await w.find("button.dependency-remove").trigger("click");
    expect(w.emitted("link")).toEqual([[3]]);
    expect(w.emitted("unlink")).toEqual([[2]]);
  });

  it("edits tags as comma separated text and saves them only when changed", async () => {
    const w = mounted({ task: task({ tags: ["bug"] }) });
    expect((w.find("input[name=tags]").element as HTMLInputElement).value).toBe("bug");
    await w.find("form").trigger("submit");
    expect(w.emitted("save")).toEqual([[{}]]);
    await w.find("input[name=tags]").setValue(" ui, bug ,, ");
    await w.find("form").trigger("submit");
    expect(w.emitted("save")?.[1]).toEqual([{ tags: ["ui", "bug"] }]);
  });

  it("closes and asks to delete", async () => {
    const w = mounted();
    await w.find("button.editor-close").trigger("click");
    await w.find("button.editor-delete").trigger("click");
    expect(w.emitted("cancel")).toHaveLength(1);
    expect(w.emitted("delete")).toHaveLength(1);
  });

  it("read only: fields disabled, only Close", () => {
    const w = mounted({ readonly: true });
    expect(w.find("fieldset").attributes("disabled")).toBeDefined();
    expect(w.findAll("button").map((b) => b.text())).toEqual(["Close"]);
    expect(w.find("button.dependency-add").exists()).toBe(false);
  });
});
