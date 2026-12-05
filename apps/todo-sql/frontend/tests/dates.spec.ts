// Node verification: dates
import { describe, expect, it } from "vitest";
import { isOverdue, localTime, today } from "../src/dates";

describe("dates", () => {
  it("shows the API's UTC times in the viewer's own zone", () => {
    const at = new Date(Date.UTC(2027, 2, 1, 9, 5));
    const two = (n: number) => String(n).padStart(2, "0");
    expect(localTime("2027-03-01 09:05:00")).toBe(`${today(at)} ${two(at.getHours())}:${two(at.getMinutes())}`);
    expect(localTime("not a time")).toBe("not a time");
  });

  it("formats the local day", () => {
    expect(today(new Date(2026, 0, 5, 23, 59))).toBe("2026-01-05");
  });

  it.each([
    ["2026-01-04", "backlog", true], ["2026-01-05", "backlog", false], ["2026-01-06", "backlog", false],
    ["2026-01-04", "done", false], [null, "backlog", false],
  ])("due %s while %s: overdue %s", (due_date, status, overdue) => {
    expect(isOverdue({ due_date, status }, "2026-01-05")).toBe(overdue);
  });
});
