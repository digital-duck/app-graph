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
    expect(w.find("header.app-topbar").exists()).toBe(false);
    expect(w.text()).toContain("Sign in");
    expect(auth.fetchCurrentUser).not.toHaveBeenCalled();
  });

  it("signed in: the top bar has the logo, the admin links and who is signed in; the sidebar the pages", async () => {
    startSession("tok");
    const { w } = await mounted();
    const bar = w.find("header.app-topbar");
    expect(bar.find("a.app-brand").attributes("href")).toBe("/projects");
    expect(bar.find("svg.app-logo").exists()).toBe(true);
    expect(bar.text()).toContain("ada@example.com");
    expect(bar.find(".app-signout").text()).toBe("Sign out");
    expect(bar.find("nav[aria-label=Admin]").text()).toContain("Users");
    expect(bar.find("nav[aria-label=Admin]").text()).toContain("Data");
    const side = w.find("aside.app-sidebar").text();
    expect(side).toMatch(/Projects.*Tasks.*Notes.*Contacts/);
    for (const gone of ["ada@example.com", "Sign out", "Users", "Data", "Search", "Reports"]) expect(side).not.toContain(gone);
    expect(w.text()).toContain("No projects yet");
  });

  it("each sidebar link starts with the same emoji as the mobile tab, as a decorative span, and keeps its plain name", async () => {
    startSession("tok");
    const { w } = await mounted();
    const links = w.findAll("aside.app-sidebar nav.app-nav a");
    expect(links.map((l) => l.find("span.app-nav-icon").text())).toEqual(["📁", "✅", "📝", "👤"]);
    for (const l of links) expect(l.find("span.app-nav-icon").attributes("aria-hidden")).toBe("true");
    expect(links.map((l) => l.find("span.app-nav-label").text())).toEqual(["Projects", "Tasks", "Notes", "Contacts"]);
    expect(links.map((l) => l.attributes("href"))).toEqual(["/projects", "/tasks", "/notes", "/contacts"]);
  });

  it("hides the admin links from non-admins", async () => {
    vi.mocked(auth.fetchCurrentUser).mockResolvedValue({ id: 2, email: "bob@example.com", is_admin: false, deleted: false });
    startSession("tok");
    const { w } = await mounted();
    expect(w.find("header.app-topbar").text()).toContain("bob@example.com");
    expect(w.find("nav[aria-label=Admin]").exists()).toBe(false);
  });

  it("sign out goes to login", async () => {
    startSession("tok");
    const { w, router } = await mounted();
    await w.find("header.app-topbar .app-signout").trigger("click");
    await flushPromises();
    expect(router.currentRoute.value.name).toBe("login");
    expect(w.find("aside.app-sidebar").exists()).toBe(false);
    expect(w.find("header.app-topbar").exists()).toBe(false);
  });
});
