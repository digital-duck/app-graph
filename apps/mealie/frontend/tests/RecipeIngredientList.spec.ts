import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import RecipeIngredientList from "../src/components/RecipeIngredientList.vue";

describe("RecipeIngredientList", () => {
  it("renders quantity, unit, food, and note", () => {
    const wrapper = mount(RecipeIngredientList, {
      props: {
        ingredients: [
          { quantity: 2, unit: "cups", food: "flour", note: "sifted", display: "2 cups flour" },
        ],
      },
    });
    expect(wrapper.text()).toContain("2");
    expect(wrapper.text()).toContain("cups");
    expect(wrapper.text()).toContain("flour");
    expect(wrapper.text()).toContain("sifted");
  });

  it("falls back to display field when quantity and food are both null", () => {
    const wrapper = mount(RecipeIngredientList, {
      props: {
        ingredients: [
          { quantity: null, unit: null, food: null, note: null, display: "Salt to taste" },
        ],
      },
    });
    expect(wrapper.text()).toContain("Salt to taste");
  });

  it("shows 'No ingredients.' for an empty list", () => {
    const wrapper = mount(RecipeIngredientList, { props: { ingredients: [] } });
    expect(wrapper.text()).toContain("No ingredients.");
  });

  it("renders one list item per ingredient", () => {
    const wrapper = mount(RecipeIngredientList, {
      props: {
        ingredients: [
          { quantity: 1, unit: "tsp", food: "salt", note: null, display: "1 tsp salt" },
          { quantity: 2, unit: "tbsp", food: "sugar", note: null, display: "2 tbsp sugar" },
        ],
      },
    });
    expect(wrapper.findAll("li")).toHaveLength(2);
  });
});
