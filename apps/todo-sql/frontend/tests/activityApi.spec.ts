// Node verification: activity_api
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { listActivity } from "../src/activityApi";

const BASE = "http://localhost:8000";
const fetchMock = vi.fn();

beforeEach(() => {
  fetchMock.mockResolvedValue({ ok: true, status: 200, text: async () => "{}" });
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => { fetchMock.mockReset(); vi.unstubAllGlobals(); });

describe("activityApi", () => {
  it("asks for the newest, or for entries older than one", async () => {
    await listActivity(7);
    expect(fetchMock.mock.calls.at(-1)![0]).toBe(`${BASE}/projects/7/activity`);
    await listActivity(7, 42);
    expect(fetchMock.mock.calls.at(-1)![0]).toBe(`${BASE}/projects/7/activity?before=42`);
  });
});
