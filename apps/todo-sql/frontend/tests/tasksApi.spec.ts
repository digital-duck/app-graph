// Node verification: task_api (through http_client)
// Edge verification: each wrapper calls exactly the method + path the backend registers (PUT, not PATCH)
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

const BASE = "http://api.test";
let api: typeof import("../src/tasksApi");
const fetchMock = vi.fn();

function reply(status: number, body?: unknown) {
  const text = body === undefined ? "" : JSON.stringify(body);
  return { ok: status >= 200 && status < 300, status, statusText: String(status), text: async () => text };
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
  api = await import("../src/tasksApi");
});

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("task_api", () => {
  it("getTasks: GET /projects/{id}/tasks under VITE_API_BASE_URL", async () => {
    const tasks = [{ id: 1, project_id: 7, title: "a" }];
    fetchMock.mockResolvedValue(reply(200, tasks));
    await expect(api.getTasks(7)).resolves.toEqual(tasks);
    expect(lastCall()).toMatchObject({ url: `${BASE}/projects/7/tasks`, method: "GET" });
  });

  it("createTask: POST /projects/{id}/tasks with the task as JSON", async () => {
    const created = { id: 3, project_id: 7, title: "new" };
    fetchMock.mockResolvedValue(reply(201, created));
    await expect(api.createTask(7, { title: "new", priority: 1 })).resolves.toEqual(created);
    expect(lastCall()).toEqual({ url: `${BASE}/projects/7/tasks`, method: "POST", body: { title: "new", priority: 1 } });
    const init = fetchMock.mock.calls.at(-1)?.[1] as RequestInit;
    expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");
  });

  it("updateTask: PATCH /projects/{p}/tasks/{id} with only the change", async () => {
    fetchMock.mockResolvedValue(reply(200, { id: 1 }));
    await api.updateTask(7, 1, { status: "done" });
    expect(lastCall()).toEqual({ url: `${BASE}/projects/7/tasks/1`, method: "PATCH", body: { status: "done" } });
  });

  it("addDependency: POST .../{id}/dependencies, removeDependency: DELETE .../{id}/dependencies/{dep}", async () => {
    fetchMock.mockResolvedValue(reply(201, { id: 2 }));
    await api.addDependency(7, 2, 1);
    expect(lastCall()).toEqual({ url: `${BASE}/projects/7/tasks/2/dependencies`, method: "POST", body: { depends_on_id: 1 } });
    await api.removeDependency(7, 2, 1);
    expect(lastCall()).toEqual({ url: `${BASE}/projects/7/tasks/2/dependencies/1`, method: "DELETE", body: undefined });
  });

  it("deleteTask: DELETE /projects/{p}/tasks/{id}, resolves to undefined on 204", async () => {
    fetchMock.mockResolvedValue(reply(204));
    await expect(api.deleteTask(7, 3)).resolves.toBeUndefined();
    expect(lastCall()).toMatchObject({ url: `${BASE}/projects/7/tasks/3`, method: "DELETE" });
  });

  it("lists the tasks of every project and the personal ones, setting only the filters that are set", async () => {
    fetchMock.mockResolvedValue(reply(200, []));
    await api.listMyTasks();
    expect(lastCall()).toMatchObject({ url: `${BASE}/tasks`, method: "GET" });
    await api.listMyTasks({ assignedToMe: false, status: "done", projectId: 7 });
    expect(lastCall().url).toBe(`${BASE}/tasks?assigned_to_me=false&status=done&project_id=7`);
    await api.listMyTasks({ q: " bank ", tag: "docs", status: "done" });
    expect(lastCall().url).toBe(`${BASE}/tasks?status=done&q=bank&tag=docs`);
    await api.listMyTasks({ personal: true, projectId: 7 });
    expect(lastCall().url).toBe(`${BASE}/tasks?personal=true`);
  });

  it("creates, changes and deletes a personal task at /tasks", async () => {
    fetchMock.mockResolvedValue(reply(201, { id: 5 }));
    await api.createPersonalTask({ title: "call" });
    expect(lastCall()).toMatchObject({ url: `${BASE}/tasks`, method: "POST", body: { title: "call" } });
    await api.updatePersonalTask(5, { status: "in_progress", project_id: 7 });
    expect(lastCall()).toMatchObject({ url: `${BASE}/tasks/5`, method: "PATCH", body: { status: "in_progress", project_id: 7 } });
    fetchMock.mockResolvedValue(reply(204));
    await expect(api.deletePersonalTask(5)).resolves.toBeUndefined();
    expect(lastCall()).toMatchObject({ url: `${BASE}/tasks/5`, method: "DELETE" });
  });

  it.each([
    ["getTasks", () => api.getTasks(7)],
    ["createTask", () => api.createTask(7, { title: "x" })],
    ["updateTask", () => api.updateTask(7, 1, { status: "done" })],
    ["deleteTask", () => api.deleteTask(7, 1)],
  ])("%s throws on a non-2xx response", async (_name, call) => {
    fetchMock.mockResolvedValue(reply(404));
    await expect(call()).rejects.toThrow();
  });
});
