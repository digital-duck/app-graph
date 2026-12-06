// Node verification: login_view
// Edge verification: auth_api calls, session start, redirect
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import * as api from "../src/authApi";
import { ApiError } from "../src/http";
import { endSession, sessionToken } from "../src/session";
import LoginView from "../src/views/LoginView.vue";

vi.mock("../src/authApi");

beforeEach(() => {
  vi.clearAllMocks();
  endSession();
  vi.mocked(api.registrationStatus).mockResolvedValue({ open: false });
  vi.mocked(api.register).mockResolvedValue({ id: 1, email: "a@b.co", is_admin: true, deleted: false });
  vi.mocked(api.login).mockResolvedValue({ access_token: "tok", token_type: "bearer" });
});

async function mounted(url = "/login") {
  const page = { template: "<p />" };
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: "/login", component: LoginView }, { path: "/:any(.*)*", component: page }],
  });
  await router.push(url);
  const w = mount(LoginView, { global: { plugins: [router] } });
  await flushPromises();
  return { w, router };
}

async function submit(w: Awaited<ReturnType<typeof mounted>>["w"]) {
  await w.find("input[type=email]").setValue("a@b.co");
  await w.find("input[type=password]").setValue("secret password");
  await w.find("form").trigger("submit");
  await flushPromises();
}

describe("LoginView", () => {
  it("signs in, starts the session and goes to the tasks", async () => {
    const { w, router } = await mounted();
    await submit(w);
    expect(api.register).not.toHaveBeenCalled();
    expect(sessionToken.value).toBe("tok");
    expect(router.currentRoute.value.path).toBe("/projects");
  });

  it("offers no registration once an account exists", async () => {
    const { w } = await mounted();
    expect(w.find("button[type=button]").exists()).toBe(false);
    expect(w.find("h1").text()).toBe("Sign in");
  });

  it("first run: creates the administrator account, then signs in", async () => {
    vi.mocked(api.registrationStatus).mockResolvedValue({ open: true });
    const { w } = await mounted();
    expect(w.text()).toContain("becomes the administrator");
    await submit(w);
    expect(api.register).toHaveBeenCalledWith("a@b.co", "secret password");
    expect(sessionToken.value).toBe("tok");
  });

  it.each([
    ["/login?redirect=/projects/3?x=1", "/projects/3?x=1"],
    ["/login?redirect=//evil.example", "/projects"],
    ["/login?redirect=https://evil.example", "/projects"],
  ])("from %s goes to %s", async (url, target) => {
    const { w, router } = await mounted(url);
    await submit(w);
    expect(router.currentRoute.value.fullPath).toBe(target);
  });

  it.each([[401, "Wrong email or password"], [409, "already registered"], [403, "Registration is closed"], [500, "Could not reach"]])(
    "explains a %i",
    async (status, message) => {
      vi.mocked(api.login).mockRejectedValue(new ApiError(status, "x"));
      const { w } = await mounted();
      await submit(w);
      expect(w.find("[role=alert]").text()).toContain(message);
      expect(sessionToken.value).toBeNull();
    },
  );
});
