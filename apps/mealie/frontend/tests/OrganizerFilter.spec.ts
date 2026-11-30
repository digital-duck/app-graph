import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import OrganizerFilter from "../src/components/OrganizerFilter.vue";

const options = [
  { slug: "vegetarian", name: "Vegetarian" },
  { slug: "vegan", name: "Vegan" },
];

describe("OrganizerFilter", () => {
  it("renders one option per entry plus the all option", () => {
    const wrapper = mount(OrganizerFilter, {
      props: { modelValue: "", options, label: "Filter by Tag" },
    });
    expect(wrapper.findAll("option")).toHaveLength(3);
  });

  it("first option has empty value and shows label", () => {
    const wrapper = mount(OrganizerFilter, {
      props: { modelValue: "", options, label: "Filter by Tag" },
    });
    const first = wrapper.findAll("option")[0];
    expect((first.element as HTMLOptionElement).value).toBe("");
    expect(first.text()).toBe("Filter by Tag");
  });

  it("reflects modelValue as selected option", () => {
    const wrapper = mount(OrganizerFilter, {
      props: { modelValue: "vegan", options, label: "Filter by Tag" },
    });
    const select = wrapper.find("select");
    expect((select.element as HTMLSelectElement).value).toBe("vegan");
  });

  it("emits update:modelValue with slug when selection changes", async () => {
    const wrapper = mount(OrganizerFilter, {
      props: { modelValue: "", options, label: "Filter by Tag" },
    });
    await wrapper.find("select").setValue("vegetarian");
    const emitted = wrapper.emitted("update:modelValue");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe("vegetarian");
  });

  it("works generically for category options (same slug/name shape)", () => {
    const catOptions = [{ slug: "breakfast", name: "Breakfast" }];
    const wrapper = mount(OrganizerFilter, {
      props: { modelValue: "", options: catOptions, label: "Filter by Category" },
    });
    expect(wrapper.text()).toContain("Breakfast");
  });
});
