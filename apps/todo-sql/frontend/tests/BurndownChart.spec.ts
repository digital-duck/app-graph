// Node verification: burndown_chart
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import BurndownChart from "../src/components/BurndownChart.vue";

const points = (...remaining: number[]) => remaining.map((r, i) => ({ date: `2027-03-0${i + 1}`, remaining: r }));
const mounted = (p: ReturnType<typeof points>) => mount(BurndownChart, { props: { points: p } });

describe("BurndownChart", () => {
  it("draws one point per day, highest value at the top, spread over the width", () => {
    const w = mounted(points(4, 2, 0));
    expect(w.find("polyline").attributes("points")).toBe("8,8 300,80 592,152");
    expect(w.find(".burndown-peak").text()).toBe("most remaining: 4");
  });

  it("describes itself to screen readers", () => {
    expect(mounted(points(3, 1)).find("svg").attributes("aria-label")).toBe("Tasks remaining, 2027-03-01 to 2027-03-02: from 3 to 1");
    expect(mounted(points(3, 1)).find("svg").attributes("role")).toBe("img");
  });

  it("names the first and last day", () => {
    const w = mounted(points(1, 1, 1));
    expect([w.find(".burndown-from").text(), w.find(".burndown-to").text()]).toEqual(["2027-03-01", "2027-03-03"]);
  });

  it("a single day is a dot in the middle, and a flat zero stays on the baseline", () => {
    expect(mounted(points(0)).find("polyline").attributes("points")).toBe("300,152");
    expect(mounted(points(0, 0)).find("polyline").attributes("points")).toBe("8,152 592,152");
  });

  it("says so without history", () => {
    const w = mounted([]);
    expect(w.find("svg").exists()).toBe(false);
    expect(w.text()).toContain("Not enough history");
  });
});
