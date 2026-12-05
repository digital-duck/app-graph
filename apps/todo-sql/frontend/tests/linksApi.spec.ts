// Node verification: link_api
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/linksApi";

const BASE = "http://localhost:8000";
const fetchMock = vi.fn();
const call = () => fetchMock.mock.calls.at(-1) as [string, RequestInit | undefined];

beforeEach(() => {
  fetchMock.mockResolvedValue({ ok: true, status: 200, text: async () => "{}" });
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => { fetchMock.mockReset(); vi.unstubAllGlobals(); });

describe("linksApi", () => {
  it("addresses the contacts of a task or a note", () => {
    expect(api.taskContacts(7, 3)).toBe("/projects/7/tasks/3/contacts");
    expect(api.noteContacts(9)).toBe("/notes/9/contacts");
  });

  it("lists, links and unlinks", async () => {
    await api.listLinks("/notes/9/contacts");
    expect(call()[0]).toBe(`${BASE}/notes/9/contacts`);
    await api.addLink("/notes/9/contacts", 4);
    expect(call()[1]?.method).toBe("POST");
    expect(JSON.parse(call()[1]?.body as string)).toEqual({ contact_id: 4 });
    fetchMock.mockResolvedValue({ ok: true, status: 204, text: async () => "" });
    await api.removeLink("/notes/9/contacts", 4);
    expect(call()[0]).toBe(`${BASE}/notes/9/contacts/4`);
    expect(call()[1]?.method).toBe("DELETE");
  });
});
