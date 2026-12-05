// Node verification: task_meta
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import TaskMeta from "../src/components/TaskMeta.vue";
import { task } from "./factory";

const text = (fields = {}) => mount(TaskMeta, { props: { task: task(fields) } }).text();

describe("TaskMeta", () => {
  it("says nothing about an ordinary task", () => {
    expect(text()).toBe("");
  });

  it("shows tags", () => {
    expect(mount(TaskMeta, { props: { task: task({ tags: ["bug", "ui"] }) } }).findAll(".tag").map((t) => t.text())).toEqual(["bug", "ui"]);
  });

  it("flags a blocked task", () => {
    expect(text({ blocked: true })).toBe("Blocked");
  });

  it("shows priority, progress and assignee", () => {
    const shown = text({ priority: 1, status: "in_progress", assignee_email: "bob@b.co" });
    expect(shown).toContain("High");
    expect(shown).toContain("In progress");
    expect(shown).toContain("bob@b.co");
  });

  it.each([["2000-01-01", "backlog", "Overdue"], ["2999-01-01", "backlog", "Due"], ["2000-01-01", "done", "Due"]] as const)(
    "due %s while %s reads %s",
    (due_date, status, word) => {
      expect(text({ due_date, status })).toBe(`${word} ${due_date}`);
    },
  );
});
