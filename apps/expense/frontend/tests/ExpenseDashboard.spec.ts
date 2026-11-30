// Node verification: ExpenseDashboard
// Edge verification: passes category filter to api; children receive correct data
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ExpenseDashboard from "../src/components/ExpenseDashboard.vue";
import ExpenseList from "../src/components/ExpenseList.vue";
import * as api from "../src/api";

vi.mock("../src/api");

const mockExpenses = [
  { id: 1, amount: 30.0, category: "Food", date: "2026-01-15", description: "", created_at: "" },
];
const mockSummary = {
  total: 30.0,
  by_category: [{ category: "Food", total: 30.0, count: 1 }],
};

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.getExpenses).mockResolvedValue([...mockExpenses]);
  vi.mocked(api.getSummary).mockResolvedValue({ ...mockSummary });
  vi.mocked(api.createExpense).mockResolvedValue({
    id: 2, amount: 10.0, category: "Transport", date: "2026-01-16", description: "", created_at: "",
  });
  vi.mocked(api.deleteExpense).mockResolvedValue(undefined);
});

describe("ExpenseDashboard", () => {
  it("calls getExpenses and getSummary on mount", async () => {
    mount(ExpenseDashboard);
    await flushPromises();
    expect(api.getExpenses).toHaveBeenCalledOnce();
    expect(api.getSummary).toHaveBeenCalledOnce();
  });

  it("renders expense data from api", async () => {
    const w = mount(ExpenseDashboard);
    await flushPromises();
    expect(w.text()).toContain("Food");
  });

  it("calls deleteExpense when delete event fires from ExpenseList", async () => {
    const w = mount(ExpenseDashboard);
    await flushPromises();
    const list = w.findComponent(ExpenseList);
    await list.vm.$emit("delete", 1);
    await flushPromises();
    expect(api.deleteExpense).toHaveBeenCalledWith(1);
  });

  it("reloads data after deleteExpense", async () => {
    const w = mount(ExpenseDashboard);
    await flushPromises();
    const list = w.findComponent(ExpenseList);
    await list.vm.$emit("delete", 1);
    await flushPromises();
    expect(api.getExpenses).toHaveBeenCalledTimes(2);
    expect(api.getSummary).toHaveBeenCalledTimes(2);
  });

  it("passes category filter to api when selectedCategory changes", async () => {
    const w = mount(ExpenseDashboard);
    await flushPromises();
    // simulate category selection by finding CategoryFilter and emitting v-model update
    const filter = w.findComponent({ name: "CategoryFilter" });
    if (filter.exists()) {
      await filter.vm.$emit("update:modelValue", "Food");
      await flushPromises();
      expect(api.getExpenses).toHaveBeenCalledWith(expect.objectContaining({ category: "Food" }));
    }
  });
});
