// Node verification: app_router
// Edge verification: protected routes need a session
import { beforeEach, describe, expect, it } from "vitest";
import { createMemoryHistory } from "vue-router";
import { createAppRouter } from "../src/router";
import { endSession, startSession } from "../src/session";

beforeEach(() => endSession());

async function visit(path: string) {
  const router = createAppRouter(createMemoryHistory());
  await router.push(path);
  return router.currentRoute.value;
}

describe("router", () => {
  it.each([["/", "/projects"], ["/nowhere", "/projects"], ["/tasks", "/tasks"], ["/projects/3", "/projects/3"], ["/users", "/users"], ["/data", "/data"]])(
    "sends a signed-out visitor of %s to login",
    async (path, redirect) => {
      const route = await visit(path);
      expect(route.name).toBe("login");
      expect(route.query.redirect).toBe(redirect);
    },
  );

  it.each([["/projects", "projects"], ["/projects/3", "project"], ["/users", "users"], ["/search", "search"], ["/reports", "reports"], ["/notes", "notes"], ["/contacts", "contacts"], ["/projects/x", "projects"]])(
    "signed in, %s is %s",
    async (path, name) => {
      startSession("tok");
      expect((await visit(path)).name).toBe(name);
    },
  );

  it("skips login when already signed in", async () => {
    startSession("tok");
    expect((await visit("/login")).name).toBe("projects");
  });
});
