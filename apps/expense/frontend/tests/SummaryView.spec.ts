// Node verification: SummaryView
// Edge verification: renders all by_category rows; does not call api
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import SummaryView from "../src/components/SummaryView.vue";

const mockSummary = {
  total: 80.0,
  by_category: [
    { category: "Food", total: 60.0, count: 3 },
    { category: "Transport", total: 20.0, count: 1 },
  ],
};

describe("SummaryView", () => {
  it("shows loading state when summary is null", () => {
    const w = mount(SummaryView, { props: { summary: null } });
    expect(w.text().toLowerCase()).toContain("loading");
  });

  it("shows total amount", () => {
    const w = mount(SummaryView, { props: { summary: mockSummary } });
    expect(w.text()).toContain("80");
  });

  it("renders a row for each category", () => {
    const w = mount(SummaryView, { props: { summary: mockSummary } });
    expect(w.text()).toContain("Food");
    expect(w.text()).toContain("Transport");
  });

  it("renders category count", () => {
    const w = mount(SummaryView, { props: { summary: mockSummary } });
    expect(w.text()).toContain("3");
  });

  it("renders category total", () => {
    const w = mount(SummaryView, { props: { summary: mockSummary } });
    expect(w.text()).toContain("60");
  });

  it("handles empty by_category gracefully", () => {
    const w = mount(SummaryView, {
      props: { summary: { total: 0, by_category: [] } },
    });
    expect(w.text()).toContain("0");
  });
});
