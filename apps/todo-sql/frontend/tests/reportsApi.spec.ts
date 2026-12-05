// Node verification: report_api
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/reportsApi";

const BASE = "http://localhost:8000";
const fetchMock = vi.fn();
const url = () => (fetchMock.mock.calls.at(-1) as [string])[0];

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(2027, 2, 9, 23, 30));
  fetchMock.mockResolvedValue({ ok: true, status: 200, text: async () => "[]" });
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => { vi.useRealTimers(); fetchMock.mockReset(); vi.unstubAllGlobals(); });

describe("reportsApi", () => {
  it("asks for a project's report with the viewer's own date", async () => {
    await api.getProjectReport(7);
    expect(url()).toBe(`${BASE}/projects/7/report?today=2027-03-09`);
  });

  it("asks for the progress of every project", async () => {
    await api.getProjectsProgress();
    expect(url()).toBe(`${BASE}/reports/projects?today=2027-03-09`);
  });
});
