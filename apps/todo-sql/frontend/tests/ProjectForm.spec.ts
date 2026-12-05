// Node verification: project_form
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import ProjectForm from "../src/components/ProjectForm.vue";

const mounted = (props = {}) => mount(ProjectForm, { props: { submitLabel: "Save", ...props } });

describe("ProjectForm", () => {
  it("emits a trimmed project with empty dates as null", async () => {
    const w = mounted();
    await w.find("input[name=name]").setValue("  Apollo ");
    await w.find("form").trigger("submit");
    expect(w.emitted("save")).toEqual([[{ name: "Apollo", description: "", status: "active", start_date: null, due_date: null }]]);
  });

  it("starts from the given project", () => {
    const initial = { name: "p", description: "d", status: "done", start_date: "2026-01-01", due_date: null };
    const w = mounted({ initial });
    expect((w.find("input[name=name]").element as HTMLInputElement).value).toBe("p");
    expect((w.find("select").element as HTMLSelectElement).value).toBe("done");
  });

  it("refuses a blank name and dates in the wrong order", async () => {
    const w = mounted();
    await w.find("form").trigger("submit");
    await w.find("input[name=name]").setValue("p");
    await w.find("input[name=start_date]").setValue("2026-02-01");
    await w.find("input[name=due_date]").setValue("2026-01-01");
    await w.find("form").trigger("submit");
    expect(w.emitted("save")).toBeUndefined();
    expect(w.find("[role=alert]").text()).toContain("before the start date");
  });

  it("emits cancel", async () => {
    const w = mounted();
    await w.find("button[type=button]").trigger("click");
    expect(w.emitted("cancel")).toHaveLength(1);
  });
});
