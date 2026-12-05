// Node verification: auth_api
// Edge verification: methods and paths are the backend's /auth routes
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fetchCurrentUser, listUsers, login, register, registrationStatus } from "../src/authApi";
import { request } from "../src/http";

vi.mock("../src/http");

beforeEach(() => vi.mocked(request).mockReset());

describe("auth_api", () => {
  it.each([
    ["register", register, "/auth/register"],
    ["login", login, "/auth/login"],
  ])("%s posts email and password as JSON", async (_name, call, path) => {
    await call("a@b.co", "secret password");
    expect(request).toHaveBeenCalledWith(path, {
      method: "POST",
      body: JSON.stringify({ email: "a@b.co", password: "secret password" }),
    });
  });

  it("fetchCurrentUser reads /auth/me", async () => {
    await fetchCurrentUser();
    expect(request).toHaveBeenCalledWith("/auth/me");
  });
});

describe("auth_api reads", () => {
  it.each([["registrationStatus", registrationStatus, "/auth/status"], ["listUsers", listUsers, "/auth/users"]])(
    "%s reads %s",
    async (_name, call, path) => {
      await call();
      expect(request).toHaveBeenCalledWith(path);
    },
  );
});
