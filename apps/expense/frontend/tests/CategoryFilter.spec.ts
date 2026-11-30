// Node verification: CategoryFilter
// Edge verification: v-model compatible; emits update:modelValue on change
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import CategoryFilter from "../src/components/CategoryFilter.vue";

describe("CategoryFilter", () => {
  it("renders All option plus one option per category", () => {
    const w = mount(CategoryFilter, {
      props: { modelValue: "", categories: ["Food", "Transport"] },
    });
    const options = w.findAll("option");
    expect(options.length).toBe(3);
  });

  it("first option has empty value (All)", () => {
    const w = mount(CategoryFilter, {
      props: { modelValue: "", categories: ["Food"] },
    });
    expect((w.findAll("option")[0].element as HTMLOptionElement).value).toBe("");
  });

  it("renders category labels", () => {
    const w = mount(CategoryFilter, {
      props: { modelValue: "", categories: ["Food", "Transport"] },
    });
    expect(w.text()).toContain("Food");
    expect(w.text()).toContain("Transport");
  });

  it("emits update:modelValue when selection changes", async () => {
    const w = mount(CategoryFilter, {
      props: { modelValue: "", categories: ["Food", "Transport"] },
    });
    await w.find("select").setValue("Food");
    expect(w.emitted("update:modelValue")).toBeTruthy();
    expect(w.emitted("update:modelValue")![0]).toEqual(["Food"]);
  });

  it("reflects modelValue as currently selected", () => {
    const w = mount(CategoryFilter, {
      props: { modelValue: "Food", categories: ["Food", "Transport"] },
    });
    const select = w.find("select").element as HTMLSelectElement;
    expect(select.value).toBe("Food");
  });

  it("emits empty string when All is selected", async () => {
    const w = mount(CategoryFilter, {
      props: { modelValue: "Food", categories: ["Food", "Transport"] },
    });
    await w.find("select").setValue("");
    expect(w.emitted("update:modelValue")![0]).toEqual([""]);
  });
});
