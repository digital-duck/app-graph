// Node verification: search_api
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/searchApi";

const BASE = "http://localhost:8000";
const fetchMock = vi.fn();
const reply = (status: number, body: unknown) => ({ ok: status < 400, status, text: async () => JSON.stringify(body) });
const url = () => (fetchMock.mock.calls.at(-1) as [string])[0];

beforeEach(() => { fetchMock.mockResolvedValue(reply(200, { total: 0, items: [] })); vi.stubGlobal("fetch", fetchMock); });
afterEach(() => { fetchMock.mockReset(); vi.unstubAllGlobals(); });

describe("searchApi", () => {
  it("sends no query string without filters", async () => {
    await api.searchTasks({});
    expect(url()).toBe(`${BASE}/search`);
  });

  it("sends only the filters that are set, with the API's names", async () => {
    await api.searchTasks({ q: " milk ", projectId: 3, tag: "bug", status: "done", assigneeId: 2, limit: 20, offset: 40 });
    const query = new URL(url()).searchParams;
    expect(Object.fromEntries(query)).toEqual({ q: "milk", project_id: "3", tag: "bug", status: "done", assignee_id: "2", limit: "20", offset: "40" });
    await api.searchTasks({ q: "  ", projectId: null, tag: "", status: "", assigneeId: null, offset: 0 });
    expect(url()).toBe(`${BASE}/search`);
  });

  it("encodes words", async () => {
    await api.searchTasks({ q: "a&b c" });
    expect(new URL(url()).searchParams.get("q")).toBe("a&b c");
  });

  it("lists a project's tags", async () => {
    fetchMock.mockResolvedValue(reply(200, ["bug"]));
    await expect(api.listTags(7)).resolves.toEqual(["bug"]);
    expect(url()).toBe(`${BASE}/projects/7/tags`);
  });
});
