// Node verification: App_vue
// Edge verification: signing out leaves the protected page
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory } from "vue-router";
import App from "../src/App.vue";
import * as auth from "../src/authApi";
import { createAppRouter } from "../src/router";
import { endSession, startSession } from "../src/session";
import * as projects from "../src/projectsApi";

vi.mock("../src/authApi");
vi.mock("../src/reportsApi", () => ({ getProjectsProgress: vi.fn().mockResolvedValue([]), getProjectReport: vi.fn() }));
vi.mock("../src/projectsApi", async (original) => ({ ...(await original<object>()), listProjects: vi.fn() }));

beforeEach(() => {
  vi.clearAllMocks();
  endSession();
  vi.mocked(auth.fetchCurrentUser).mockResolvedValue({ id: 1, email: "ada@example.com", is_admin: true, deleted: false });
  vi.mocked(auth.registrationStatus).mockResolvedValue({ open: false });
  vi.mocked(projects.listProjects).mockResolvedValue([]);
});

async function mounted() {
  const router = createAppRouter(createMemoryHistory());
  await router.push("/projects");
  const w = mount(App, { global: { plugins: [router] } });
  await flushPromises();
  return { w, router };
}

describe("App", () => {
  it("signed out: login page, no app bar, no user request", async () => {
    const { w } = await mounted();
    expect(w.find("aside.app-sidebar").exists()).toBe(false);
    expect(w.text()).toContain("Sign in");
    expect(auth.fetchCurrentUser).not.toHaveBeenCalled();
  });

  it("signed in: shows who, and the projects", async () => {
    startSession("tok");
    const { w } = await mounted();
    expect(w.find("aside.app-sidebar").text()).toContain("ada@example.com");
    expect(w.text()).toContain("No projects yet");
    expect(w.find("aside.app-sidebar").text()).toContain("Users");
    expect(w.find("aside.app-sidebar").text()).toContain("Data");
    expect(w.find("aside.app-sidebar").text()).not.toContain("Search");
    expect(w.find("aside.app-sidebar").text()).not.toContain("Reports");
    expect(w.find("aside.app-sidebar").text()).toContain("Notes");
    expect(w.find("aside.app-sidebar").text()).toContain("Tasks");
    expect(w.find("aside.app-sidebar").text()).toContain("Contacts");
  });

  it("hides the users link from non-admins", async () => {
    vi.mocked(auth.fetchCurrentUser).mockResolvedValue({ id: 2, email: "bob@example.com", is_admin: false, deleted: false });
    startSession("tok");
    const { w } = await mounted();
    expect(w.find("aside.app-sidebar").text()).not.toContain("Users");
    expect(w.find("aside.app-sidebar").text()).not.toContain("Data");
  });

  it("sign out goes to login", async () => {
    startSession("tok");
    const { w, router } = await mounted();
    await w.find("aside button").trigger("click");
    await flushPromises();
    expect(router.currentRoute.value.name).toBe("login");
    expect(w.find("aside.app-sidebar").exists()).toBe(false);
  });
});
