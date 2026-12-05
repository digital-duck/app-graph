// Node verification: milestone_api
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/milestonesApi";

const BASE = "http://localhost:8000";
const fetchMock = vi.fn();

const reply = (status: number, body?: unknown) => ({ ok: status < 400, status, text: async () => (body === undefined ? "" : JSON.stringify(body)) });
function lastCall() {
  const [url, init] = fetchMock.mock.calls.at(-1) as [string, RequestInit];
  return { url, method: init.method ?? "GET", body: init.body ? JSON.parse(init.body as string) : undefined };
}

beforeEach(() => vi.stubGlobal("fetch", fetchMock));
afterEach(() => { fetchMock.mockReset(); vi.unstubAllGlobals(); });

describe("milestonesApi", () => {
  it("lists", async () => {
    fetchMock.mockResolvedValue(reply(200, []));
    await expect(api.listMilestones(7)).resolves.toEqual([]);
    expect(lastCall()).toEqual({ url: `${BASE}/projects/7/milestones`, method: "GET", body: undefined });
  });

  it("creates with POST and updates with PUT (not PATCH)", async () => {
    fetchMock.mockResolvedValue(reply(200, { id: 1 }));
    await api.createMilestone(7, { name: "Beta", due_date: null });
    expect(lastCall()).toEqual({ url: `${BASE}/projects/7/milestones`, method: "POST", body: { name: "Beta", due_date: null } });
    await api.updateMilestone(7, 1, { name: "B", due_date: "2027-01-01" });
    expect(lastCall()).toEqual({ url: `${BASE}/projects/7/milestones/1`, method: "PUT", body: { name: "B", due_date: "2027-01-01" } });
  });

  it("deletes", async () => {
    fetchMock.mockResolvedValue(reply(204));
    await expect(api.deleteMilestone(7, 1)).resolves.toBeUndefined();
    expect(lastCall().method).toBe("DELETE");
  });
});
