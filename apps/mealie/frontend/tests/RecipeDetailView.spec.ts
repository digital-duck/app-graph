import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import RecipeDetailView from "../src/components/RecipeDetailView.vue";
import { getRecipe } from "../src/api";

vi.mock("../src/api", () => ({
  getRecipe: vi.fn(),
}));

const mockRecipe = {
  slug: "banana-bread",
  name: "Banana Bread",
  description: "Moist and easy",
  tags: [],
  recipe_category: [],
  tools: [],
  recipe_ingredient: [
    { quantity: 2, unit: "cups", food: "flour", note: null, display: "2 cups flour" },
  ],
  recipe_instructions: [{ id: "s1", title: "Mix", text: "Mix everything" }],
  notes: [],
};

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(getRecipe).mockResolvedValue(mockRecipe);
});

describe("RecipeDetailView", () => {
  it("calls getRecipe with the slug prop on mount", async () => {
    mount(RecipeDetailView, { props: { slug: "banana-bread" } });
    await flushPromises();
    expect(vi.mocked(getRecipe)).toHaveBeenCalledWith("banana-bread");
  });

  it("shows loading state before recipe resolves", () => {
    const wrapper = mount(RecipeDetailView, { props: { slug: "banana-bread" } });
    expect(wrapper.text()).toContain("Loading");
  });

  it("renders recipe name after load", async () => {
    const wrapper = mount(RecipeDetailView, { props: { slug: "banana-bread" } });
    await flushPromises();
    expect(wrapper.text()).toContain("Banana Bread");
  });

  it("passes ingredients to RecipeIngredientList", async () => {
    const wrapper = mount(RecipeDetailView, { props: { slug: "banana-bread" } });
    await flushPromises();
    const ingredientList = wrapper.findComponent({ name: "RecipeIngredientList" });
    expect(ingredientList.exists()).toBe(true);
    expect(ingredientList.props("ingredients")).toEqual(mockRecipe.recipe_ingredient);
  });

  it("emits back when Back button clicked", async () => {
    const wrapper = mount(RecipeDetailView, { props: { slug: "banana-bread" } });
    await flushPromises();
    const back = wrapper.findAll("button").find((b) => b.text().toLowerCase().includes("back"));
    await back?.trigger("click");
    expect(wrapper.emitted("back")).toBeTruthy();
  });

  it("emits edit with slug when Edit button clicked", async () => {
    const wrapper = mount(RecipeDetailView, { props: { slug: "banana-bread" } });
    await flushPromises();
    const edit = wrapper.findAll("button").find((b) => b.text().toLowerCase().includes("edit"));
    await edit?.trigger("click");
    const emitted = wrapper.emitted("edit");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe("banana-bread");
  });
});
