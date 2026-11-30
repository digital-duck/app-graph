import { describe, it, expect, vi } from "vitest";
import { mount } from "@vue/test-utils";
import RecipeList from "../src/components/RecipeList.vue";

vi.mock("../src/api", () => ({}));

const makeRecipe = (slug: string) => ({
  slug,
  name: `Recipe ${slug}`,
  description: "",
  tags: [],
  recipe_category: [],
  tools: [],
});

describe("RecipeList", () => {
  it("shows empty state when recipes array is empty", () => {
    const wrapper = mount(RecipeList, { props: { recipes: [] } });
    expect(wrapper.text()).toContain("No recipes found.");
  });

  it("renders a RecipeCard for each recipe", () => {
    const recipes = [makeRecipe("a"), makeRecipe("b"), makeRecipe("c")];
    const wrapper = mount(RecipeList, { props: { recipes } });
    const cards = wrapper.findAllComponents({ name: "RecipeCard" });
    expect(cards).toHaveLength(3);
  });

  it("forwards click event from RecipeCard unchanged", async () => {
    const recipes = [makeRecipe("a")];
    const wrapper = mount(RecipeList, { props: { recipes } });
    const card = wrapper.findComponent({ name: "RecipeCard" });
    await card.vm.$emit("click", "a");
    const emitted = wrapper.emitted("click");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe("a");
  });

  it("forwards delete event from RecipeCard unchanged", async () => {
    const recipes = [makeRecipe("a")];
    const wrapper = mount(RecipeList, { props: { recipes } });
    const card = wrapper.findComponent({ name: "RecipeCard" });
    await card.vm.$emit("delete", "a");
    const emitted = wrapper.emitted("delete");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe("a");
  });
});
