// Node verification: ExpenseList
// Edge verification: forwards delete event from ExpenseItem; does not call api
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import ExpenseList from "../src/components/ExpenseList.vue";

const mockExpenses = [
  { id: 1, amount: 10.0, category: "Food", date: "2026-01-15", description: "", created_at: "" },
  { id: 2, amount: 25.5, category: "Transport", date: "2026-01-16", description: "bus", created_at: "" },
];

describe("ExpenseList", () => {
  it("renders empty state when expenses array is empty", () => {
    const w = mount(ExpenseList, { props: { expenses: [] } });
    expect(w.text()).toContain("No expenses");
  });

  it("renders one row per expense", () => {
    const w = mount(ExpenseList, { props: { expenses: mockExpenses } });
    expect(w.text()).toContain("Food");
    expect(w.text()).toContain("Transport");
  });

  it("forwards delete event from child with correct id", async () => {
    const w = mount(ExpenseList, { props: { expenses: mockExpenses } });
    await w.find("button").trigger("click");
    expect(w.emitted("delete")).toBeTruthy();
    expect(w.emitted("delete")![0]).toEqual([1]);
  });
});
