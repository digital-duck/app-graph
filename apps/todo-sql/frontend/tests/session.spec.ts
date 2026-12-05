// Node verification: session
import { beforeEach, describe, expect, it, vi } from "vitest";

beforeEach(() => {
  localStorage.clear();
  vi.resetModules();
});

describe("session", () => {
  it("starts signed out", async () => {
    const { sessionToken } = await import("../src/session");
    expect(sessionToken.value).toBeNull();
  });

  it("restores a stored token after a reload", async () => {
    (await import("../src/session")).startSession("abc");
    vi.resetModules();
    expect((await import("../src/session")).sessionToken.value).toBe("abc");
  });

  it("endSession forgets the token", async () => {
    const session = await import("../src/session");
    session.startSession("abc");
    session.endSession();
    expect(session.sessionToken.value).toBeNull();
    expect(localStorage.length).toBe(0);
  });
});
