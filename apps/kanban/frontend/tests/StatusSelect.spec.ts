import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import StatusSelect from "../src/components/StatusSelect.vue";

const ALL_STATUSES = ["backlog", "in_progress", "done"] as const;

describe("StatusSelect", () => {
  it("renders one option per status", () => {
    const wrapper = mount(StatusSelect, {
      props: { modelValue: "backlog", statuses: [...ALL_STATUSES] },
    });
    const options = wrapper.findAll("option");
    expect(options).toHaveLength(3);
  });

  it("reflects modelValue as selected option", () => {
    const wrapper = mount(StatusSelect, {
      props: { modelValue: "in_progress", statuses: [...ALL_STATUSES] },
    });
    const select = wrapper.find("select");
    expect((select.element as HTMLSelectElement).value).toBe("in_progress");
  });

  it("emits update:modelValue when selection changes", async () => {
    const wrapper = mount(StatusSelect, {
      props: { modelValue: "backlog", statuses: [...ALL_STATUSES] },
    });
    const select = wrapper.find("select");
    await select.setValue("done");
    const emitted = wrapper.emitted("update:modelValue");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe("done");
  });

  it("emits in_progress when that option is selected", async () => {
    const wrapper = mount(StatusSelect, {
      props: { modelValue: "backlog", statuses: [...ALL_STATUSES] },
    });
    await wrapper.find("select").setValue("in_progress");
    expect(wrapper.emitted("update:modelValue")![0][0]).toBe("in_progress");
  });

  it("option values match status strings exactly", () => {
    const wrapper = mount(StatusSelect, {
      props: { modelValue: "backlog", statuses: [...ALL_STATUSES] },
    });
    const values = wrapper.findAll("option").map((o) => (o.element as HTMLOptionElement).value);
    expect(values).toEqual(["backlog", "in_progress", "done"]);
  });
});
