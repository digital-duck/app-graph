import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import RecipeDashboard from "../src/components/RecipeDashboard.vue";
import { getRecipes, getTags, getCategories, deleteRecipe, getRecipe } from "../src/api";

vi.mock("../src/api", () => ({
  getRecipes: vi.fn(),
  getTags: vi.fn(),
  getCategories: vi.fn(),
  getRecipe: vi.fn(),
  createRecipe: vi.fn(),
  updateRecipe: vi.fn(),
  deleteRecipe: vi.fn(),
}));

const mockRecipes = {
  page: 1,
  per_page: 50,
  total: 1,
  total_pages: 1,
  items: [
    { slug: "banana-bread", name: "Banana Bread", description: "", tags: [], recipe_category: [], tools: [] },
  ],
};

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(getRecipes).mockResolvedValue(mockRecipes);
  vi.mocked(getTags).mockResolvedValue([{ id: "t1", slug: "dessert", name: "Dessert" }]);
  vi.mocked(getCategories).mockResolvedValue([{ id: "c1", slug: "breakfast", name: "Breakfast" }]);
  vi.mocked(deleteRecipe).mockResolvedValue(mockRecipes.items[0] as never);
  vi.mocked(getRecipe).mockResolvedValue({
    ...mockRecipes.items[0],
    recipe_ingredient: [],
    recipe_instructions: [],
    notes: [],
  } as never);
});

describe("RecipeDashboard", () => {
  it("calls getRecipes, getTags, and getCategories on mount", async () => {
    mount(RecipeDashboard);
    await flushPromises();
    expect(vi.mocked(getRecipes)).toHaveBeenCalledOnce();
    expect(vi.mocked(getTags)).toHaveBeenCalledOnce();
    expect(vi.mocked(getCategories)).toHaveBeenCalledOnce();
  });

  it("renders RecipeList in the default (list) view", async () => {
    const wrapper = mount(RecipeDashboard);
    await flushPromises();
    expect(wrapper.findComponent({ name: "RecipeList" }).exists()).toBe(true);
  });

  it("reloads data when the tag filter changes", async () => {
    const wrapper = mount(RecipeDashboard);
    await flushPromises();
    const tagFilter = wrapper.findAllComponents({ name: "OrganizerFilter" })[0];
    await tagFilter.vm.$emit("update:modelValue", "dessert");
    await flushPromises();
    expect(vi.mocked(getRecipes)).toHaveBeenCalledTimes(2);
    expect(vi.mocked(getRecipes)).toHaveBeenLastCalledWith(
      expect.objectContaining({ tags: "dessert" }),
    );
  });

  it("deletes a recipe and reloads on card delete event", async () => {
    const wrapper = mount(RecipeDashboard);
    await flushPromises();
    const list = wrapper.findComponent({ name: "RecipeList" });
    await list.vm.$emit("delete", "banana-bread");
    await flushPromises();
    expect(vi.mocked(deleteRecipe)).toHaveBeenCalledWith("banana-bread");
    expect(vi.mocked(getRecipes)).toHaveBeenCalledTimes(2);
  });

  it("switches to form view (create mode) on New Recipe click", async () => {
    const wrapper = mount(RecipeDashboard);
    await flushPromises();
    const newBtn = wrapper.findAll("button").find((b) => b.text().toLowerCase().includes("new recipe"));
    await newBtn?.trigger("click");
    await flushPromises();
    const form = wrapper.findComponent({ name: "RecipeForm" });
    expect(form.exists()).toBe(true);
    expect(form.props("recipe")).toBeNull();
  });

  it("switches to detail view on card click", async () => {
    const wrapper = mount(RecipeDashboard);
    await flushPromises();
    const list = wrapper.findComponent({ name: "RecipeList" });
    await list.vm.$emit("click", "banana-bread");
    await flushPromises();
    const detail = wrapper.findComponent({ name: "RecipeDetailView" });
    expect(detail.exists()).toBe(true);
    expect(detail.props("slug")).toBe("banana-bread");
  });

  it("switches to detail view and reloads on form saved", async () => {
    const wrapper = mount(RecipeDashboard);
    await flushPromises();
    const newBtn = wrapper.findAll("button").find((b) => b.text().toLowerCase().includes("new recipe"));
    await newBtn?.trigger("click");
    await flushPromises();

    const form = wrapper.findComponent({ name: "RecipeForm" });
    await form.vm.$emit("saved", "banana-bread");
    await flushPromises();

    const detail = wrapper.findComponent({ name: "RecipeDetailView" });
    expect(detail.exists()).toBe(true);
    expect(vi.mocked(getRecipes)).toHaveBeenCalledTimes(2);
  });
});
