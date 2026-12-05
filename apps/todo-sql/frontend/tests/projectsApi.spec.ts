// Node verification: project_api
// Edge verification: each wrapper calls exactly the method + path the backend registers
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

const BASE = "http://api.test";
let api: typeof import("../src/projectsApi");
const fetchMock = vi.fn();

const input = { name: "p", description: "", status: "active" as const, start_date: null, due_date: null };

beforeAll(async () => {
  vi.stubEnv("VITE_API_BASE_URL", BASE);
  vi.resetModules();
  api = await import("../src/projectsApi");
});

beforeEach(() => {
  fetchMock.mockReset();
  fetchMock.mockResolvedValue({ ok: true, status: 200, statusText: "OK", text: async () => "{}" });
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => vi.unstubAllGlobals());

describe("project_api", () => {
  it.each([
    ["listProjects", () => api.listProjects(), "GET", "/projects", undefined],
    ["getProject", () => api.getProject(3), "GET", "/projects/3", undefined],
    ["createProject", () => api.createProject(input), "POST", "/projects", input],
    ["updateProject", () => api.updateProject(3, input), "PUT", "/projects/3", input],
    ["deleteProject", () => api.deleteProject(3), "DELETE", "/projects/3", undefined],
    ["listMembers", () => api.listMembers(3), "GET", "/projects/3/members", undefined],
    ["addMember", () => api.addMember(3, "a@b.co", "viewer"), "POST", "/projects/3/members", { email: "a@b.co", role: "viewer" }],
    ["setMemberRole", () => api.setMemberRole(3, 4, "manager"), "PUT", "/projects/3/members/4", { role: "manager" }],
    ["removeMember", () => api.removeMember(3, 4), "DELETE", "/projects/3/members/4", undefined],
  ])("%s", async (_name, call, method, path, body) => {
    await call();
    const [url, init] = fetchMock.mock.calls.at(-1) as [string, RequestInit | undefined];
    expect(url).toBe(`${BASE}${path}`);
    expect(init?.method ?? "GET").toBe(method);
    expect(init?.body === undefined ? undefined : JSON.parse(String(init.body))).toEqual(body);
  });
});
