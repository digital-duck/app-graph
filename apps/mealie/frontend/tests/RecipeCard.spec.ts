import { describe, it, expect, vi } from "vitest";
import { mount } from "@vue/test-utils";
import RecipeCard from "../src/components/RecipeCard.vue";

vi.mock("../src/api", () => ({}));

const recipe = {
  slug: "banana-bread",
  name: "Banana Bread",
  description: "Moist and easy",
  tags: [{ id: "t1", slug: "dessert", name: "Dessert" }],
  recipe_category: [],
  tools: [],
};

describe("RecipeCard", () => {
  it("renders recipe name", () => {
    const wrapper = mount(RecipeCard, { props: { recipe } });
    expect(wrapper.text()).toContain("Banana Bread");
  });

  it("renders description when present", () => {
    const wrapper = mount(RecipeCard, { props: { recipe } });
    expect(wrapper.text()).toContain("Moist and easy");
  });

  it("does not render description paragraph when absent", () => {
    const noDesc = { ...recipe, description: undefined };
    const wrapper = mount(RecipeCard, { props: { recipe: noDesc } });
    expect(wrapper.find("p").exists()).toBe(false);
  });

  it("renders tag chips", () => {
    const wrapper = mount(RecipeCard, { props: { recipe } });
    expect(wrapper.text()).toContain("Dessert");
  });

  it("emits click with slug when title clicked", async () => {
    const wrapper = mount(RecipeCard, { props: { recipe } });
    await wrapper.find("h3").trigger("click");
    const emitted = wrapper.emitted("click");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe("banana-bread");
  });

  it("emits delete with slug when Delete clicked, without emitting click", async () => {
    const wrapper = mount(RecipeCard, { props: { recipe } });
    await wrapper.find("button").trigger("click");
    const emitted = wrapper.emitted("delete");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe("banana-bread");
    expect(wrapper.emitted("click")).toBeFalsy();
  });
});
