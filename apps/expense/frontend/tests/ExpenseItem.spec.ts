// Node verification: ExpenseItem
// Edge verification: emits 'delete' with correct id; no api calls
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import ExpenseItem from "../src/components/ExpenseItem.vue";

const mockExpense = {
  id: 1,
  amount: 42.5,
  category: "Food",
  date: "2026-01-15",
  description: "lunch",
  created_at: "2026-01-15T09:00:00Z",
};

describe("ExpenseItem", () => {
  it("renders amount formatted to 2 decimal places", () => {
    const w = mount(ExpenseItem, { props: { expense: mockExpense } });
    expect(w.text()).toContain("42.50");
  });

  it("renders category", () => {
    const w = mount(ExpenseItem, { props: { expense: mockExpense } });
    expect(w.text()).toContain("Food");
  });

  it("renders date", () => {
    const w = mount(ExpenseItem, { props: { expense: mockExpense } });
    expect(w.text()).toContain("2026-01-15");
  });

  it("renders description", () => {
    const w = mount(ExpenseItem, { props: { expense: mockExpense } });
    expect(w.text()).toContain("lunch");
  });

  it("emits delete with correct id when button clicked", async () => {
    const w = mount(ExpenseItem, { props: { expense: mockExpense } });
    await w.find("button").trigger("click");
    expect(w.emitted("delete")).toBeTruthy();
    expect(w.emitted("delete")![0]).toEqual([1]);
  });
});
