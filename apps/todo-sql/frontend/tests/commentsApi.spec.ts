// Node verification: comment_api
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/commentsApi";

const BASE = "http://localhost:8000";
const fetchMock = vi.fn();
const call = () => fetchMock.mock.calls.at(-1) as [string, RequestInit | undefined];

beforeEach(() => {
  fetchMock.mockResolvedValue({ ok: true, status: 200, text: async () => "{}" });
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => { fetchMock.mockReset(); vi.unstubAllGlobals(); });

describe("commentsApi", () => {
  it("addresses a thread on a task or on a note", () => {
    expect(api.taskComments(7, 3)).toBe("/projects/7/tasks/3/comments");
    expect(api.noteComments(9)).toBe("/notes/9/comments");
  });

  it("lists, adds and deletes", async () => {
    await api.listComments("/notes/9/comments");
    expect(call()[0]).toBe(`${BASE}/notes/9/comments`);
    await api.addComment("/notes/9/comments", "hi");
    expect(call()[1]?.method).toBe("POST");
    expect(JSON.parse(call()[1]?.body as string)).toEqual({ body: "hi" });
    fetchMock.mockResolvedValue({ ok: true, status: 204, text: async () => "" });
    await api.deleteComment("/notes/9/comments", 4);
    expect(call()[0]).toBe(`${BASE}/notes/9/comments/4`);
    expect(call()[1]?.method).toBe("DELETE");
  });
});
