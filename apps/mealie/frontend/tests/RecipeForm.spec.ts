import { describe, it, expect, vi, afterEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import RecipeForm from "../src/components/RecipeForm.vue";
import type { Recipe } from "../src/api";

vi.mock("../src/api", () => ({
  createRecipe: vi.fn(),
  updateRecipe: vi.fn(),
}));

const mockRecipe: Recipe = {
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

afterEach(() => {
  vi.clearAllMocks();
  vi.restoreAllMocks();
});

describe("RecipeForm — create mode (recipe=null)", () => {
  it("renders empty name input", () => {
    const wrapper = mount(RecipeForm, { props: { recipe: null } });
    const nameInput = wrapper.find("input[type='text']");
    expect((nameInput.element as HTMLInputElement).value).toBe("");
  });

  it("calls createRecipe on submit and emits saved with slug", async () => {
    const { createRecipe } = await import("../src/api");
    vi.mocked(createRecipe).mockResolvedValue("banana-bread");

    const wrapper = mount(RecipeForm, { props: { recipe: null } });
    await wrapper.find("input[type='text']").setValue("Banana Bread");
    await wrapper.find("form").trigger("submit.prevent");
    await wrapper.vm.$nextTick();

    expect(createRecipe).toHaveBeenCalledWith("Banana Bread");
    expect(wrapper.emitted("saved")).toBeTruthy();
    expect(wrapper.emitted("saved")![0][0]).toBe("banana-bread");
  });

  it("saves description and steps with a follow-up updateRecipe", async () => {
    const { createRecipe, updateRecipe } = await import("../src/api");
    vi.mocked(createRecipe).mockResolvedValue("bake-bread");

    const wrapper = mount(RecipeForm, { props: { recipe: null } });
    await wrapper.find("input[type='text']").setValue("Bake Bread");
    await wrapper.find(".field textarea").setValue("homemade");
    await wrapper.find("form").trigger("submit.prevent");
    await flushPromises();

    expect(updateRecipe).toHaveBeenCalledWith(
      "bake-bread",
      expect.objectContaining({ slug: "bake-bread", description: "homemade" }),
    );
    expect(wrapper.emitted("saved")![0][0]).toBe("bake-bread");
  });

  it("alerts when saving fails", async () => {
    const alertSpy = vi.spyOn(window, "alert").mockImplementation(() => {});
    const { createRecipe } = await import("../src/api");
    vi.mocked(createRecipe).mockRejectedValue(new Error("HTTP 409"));

    const wrapper = mount(RecipeForm, { props: { recipe: null } });
    await wrapper.find("input[type='text']").setValue("Bake Bread");
    await wrapper.find("form").trigger("submit.prevent");
    await flushPromises();

    expect(alertSpy).toHaveBeenCalledWith(expect.stringContaining("HTTP 409"));
    expect(wrapper.emitted("saved")).toBeFalsy();
  });

  it("alerts and does not call createRecipe when name is empty", async () => {
    const alertSpy = vi.spyOn(window, "alert").mockImplementation(() => {});
    const { createRecipe } = await import("../src/api");

    const wrapper = mount(RecipeForm, { props: { recipe: null } });
    await wrapper.find("form").trigger("submit.prevent");

    expect(alertSpy).toHaveBeenCalled();
    expect(createRecipe).not.toHaveBeenCalled();
  });

  it("adds an ingredient via the add-ingredient button", async () => {
    const wrapper = mount(RecipeForm, { props: { recipe: null } });
    const inputs = wrapper.findAll(".new-ingredient input");
    await inputs[0].setValue("2");
    await inputs[1].setValue("cups");
    await inputs[2].setValue("flour");
    await wrapper.find(".new-ingredient button").trigger("click");
    expect(wrapper.text()).toContain("flour");
  });

  it("emits cancelled on cancel button click", async () => {
    const wrapper = mount(RecipeForm, { props: { recipe: null } });
    const cancel = wrapper.findAll("button").find((b) => b.text().toLowerCase().includes("cancel"));
    await cancel?.trigger("click");
    expect(wrapper.emitted("cancelled")).toBeTruthy();
  });
});

describe("RecipeForm — edit mode (recipe=Recipe)", () => {
  it("pre-populates fields from recipe prop on mount", async () => {
    const wrapper = mount(RecipeForm, { props: { recipe: mockRecipe } });
    await wrapper.vm.$nextTick();
    const nameInput = wrapper.find("input[type='text']");
    expect((nameInput.element as HTMLInputElement).value).toBe("Banana Bread");
    expect(wrapper.text()).toContain("flour");
  });

  it("calls updateRecipe on submit and emits saved with result slug", async () => {
    const { updateRecipe } = await import("../src/api");
    vi.mocked(updateRecipe).mockResolvedValue({ ...mockRecipe, name: "Updated Bread" });

    const wrapper = mount(RecipeForm, { props: { recipe: mockRecipe } });
    await wrapper.vm.$nextTick();
    await wrapper.find("form").trigger("submit.prevent");
    await wrapper.vm.$nextTick();

    expect(updateRecipe).toHaveBeenCalledWith(
      "banana-bread",
      expect.objectContaining({ name: "Banana Bread" }),
    );
    expect(wrapper.emitted("saved")).toBeTruthy();
    expect(wrapper.emitted("saved")![0][0]).toBe("banana-bread");
  });
});
