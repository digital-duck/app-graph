// Node verification: api_client
// Edge verification: each wrapper calls exactly the method + path the backend registers (PUT, not PATCH)
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

const BASE = "http://api.test";
let api: typeof import("../src/api");
const fetchMock = vi.fn();

function reply(status: number, body?: unknown) {
  const text = body === undefined ? "" : JSON.stringify(body);
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    headers: new Map([["content-type", "application/json"]]),
    json: async () => (text ? JSON.parse(text) : undefined),
    text: async () => text,
  };
}

function lastCall(): { url: string; method: string; body: unknown } {
  const [url, init] = fetchMock.mock.calls.at(-1) as [string, RequestInit | undefined];
  return {
    url: String(url),
    method: (init?.method ?? "GET").toUpperCase(),
    body: init?.body === undefined ? undefined : JSON.parse(String(init.body)),
  };
}

beforeAll(async () => {
  vi.stubEnv("VITE_API_BASE_URL", BASE); // read when the module loads: stub first, then import
  vi.resetModules();
  api = await import("../src/api");
});

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("api_client", () => {
  it("getTodos: GET /todos under VITE_API_BASE_URL, returns the list", async () => {
    const todos = [{ id: 1, title: "buy milk", completed: false }];
    fetchMock.mockResolvedValue(reply(200, todos));
    await expect(api.getTodos()).resolves.toEqual(todos);
    expect(lastCall()).toMatchObject({ url: `${BASE}/todos`, method: "GET" });
  });

  it("createTodo: POST /todos with {title}, returns the created Todo", async () => {
    const created = { id: 3, title: "new", completed: false };
    fetchMock.mockResolvedValue(reply(201, created));
    await expect(api.createTodo("new")).resolves.toEqual(created);
    expect(lastCall()).toEqual({ url: `${BASE}/todos`, method: "POST", body: { title: "new" } });
  });

  it("toggleTodo: PUT (not PATCH) /todos/{id} with {completed}", async () => {
    const updated = { id: 1, title: "buy milk", completed: true };
    fetchMock.mockResolvedValue(reply(200, updated));
    await expect(api.toggleTodo(1, true)).resolves.toEqual(updated);
    expect(lastCall()).toEqual({ url: `${BASE}/todos/1`, method: "PUT", body: { completed: true } });
  });

  it("deleteTodo: DELETE /todos/{id}, resolves to undefined on 204", async () => {
    fetchMock.mockResolvedValue(reply(204));
    await expect(api.deleteTodo(7)).resolves.toBeUndefined();
    expect(lastCall()).toMatchObject({ url: `${BASE}/todos/7`, method: "DELETE" });
  });

  it("sends JSON on writes", async () => {
    fetchMock.mockResolvedValue(reply(201, { id: 1, title: "x", completed: false }));
    await api.createTodo("x");
    const init = fetchMock.mock.calls.at(-1)?.[1] as RequestInit;
    const headers = new Headers(init.headers);
    expect(headers.get("Content-Type")).toBe("application/json");
  });

  it.each([
    ["getTodos", () => api.getTodos()],
    ["createTodo", () => api.createTodo("x")],
    ["toggleTodo", () => api.toggleTodo(1, true)],
    ["deleteTodo", () => api.deleteTodo(1)],
  ])("%s throws on a non-2xx response", async (_name, call) => {
    fetchMock.mockResolvedValue(reply(404, { detail: "Todo not found" }));
    await expect(call()).rejects.toThrow();
  });
});
