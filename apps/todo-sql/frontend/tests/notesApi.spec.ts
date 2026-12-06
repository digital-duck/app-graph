// Node verification: note_api
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/notesApi";

const BASE = "http://localhost:8000";
const fetchMock = vi.fn();
const call = () => fetchMock.mock.calls.at(-1) as [string, RequestInit | undefined];

beforeEach(() => {
  fetchMock.mockResolvedValue({ ok: true, status: 200, text: async () => "{}" });
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => { fetchMock.mockReset(); vi.unstubAllGlobals(); });

const input: api.NoteInput = { title: "T", kind: "book", body: "b", url: null, author: "Ann", tags: ["x"], projectId: 3 };

describe("notesApi", () => {
  it("names the kinds", () => {
    expect(api.KINDS).toEqual(["note", "article", "video", "book", "link", "task"]);
    expect(api.KIND_NAMES.article).toBe("Article");
  });

  it("lists with no parameters as exactly /notes", async () => {
    await api.listNotes();
    expect(call()[0]).toBe(`${BASE}/notes`);
  });

  it("sends only the filters that are set", async () => {
    await api.listNotes({ q: "  rust ", kind: "video", tag: "talk", projectId: 4, limit: 20, offset: 40 });
    expect(call()[0]).toBe(`${BASE}/notes?q=rust&kind=video&tag=talk&project_id=4&limit=20&offset=40`);
    await api.listNotes({ q: " ", kind: "", tag: "", projectId: null, offset: 0 });
    expect(call()[0]).toBe(`${BASE}/notes`);
  });

  it("personal replaces the project filter", async () => {
    await api.listNotes({ personal: true, projectId: 4 });
    expect(call()[0]).toBe(`${BASE}/notes?personal=true`);
  });

  it("lists tags", async () => {
    await api.listNoteTags();
    expect(call()[0]).toBe(`${BASE}/notes/tags`);
  });

  it("creates with the project, snake-cased", async () => {
    await api.createNote(input);
    expect(call()[0]).toBe(`${BASE}/notes`);
    expect(call()[1]?.method).toBe("POST");
    expect(JSON.parse(call()[1]?.body as string)).toEqual({ title: "T", kind: "book", body: "b", url: null, author: "Ann", tags: ["x"], project_id: 3 });
  });

  it("updates without the project, and deletes", async () => {
    await api.updateNote(9, input);
    expect(call()[0]).toBe(`${BASE}/notes/9`);
    expect(call()[1]?.method).toBe("PATCH");
    expect(JSON.parse(call()[1]?.body as string)).toEqual({ title: "T", kind: "book", body: "b", url: null, author: "Ann", tags: ["x"] });
    fetchMock.mockResolvedValue({ ok: true, status: 204, text: async () => "" });
    await api.deleteNote(9);
    expect(call()[0]).toBe(`${BASE}/notes/9`);
    expect(call()[1]?.method).toBe("DELETE");
  });
});
