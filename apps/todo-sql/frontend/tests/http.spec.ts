// Node verification: http_client
// Edge verification: the session's token is sent; a 401 for it ends the session
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, request } from "../src/http";
import { endSession, sessionToken, startSession } from "../src/session";

const fetchMock = vi.fn();
const reply = (status: number) => ({ ok: status < 300, status, statusText: String(status), text: async () => "{}" });
const sentHeaders = () => new Headers((fetchMock.mock.calls.at(-1)?.[1] as RequestInit).headers);

beforeEach(() => {
  endSession();
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => vi.unstubAllGlobals());

describe("http_client", () => {
  it("sends no Authorization header when signed out", async () => {
    fetchMock.mockResolvedValue(reply(200));
    await request("/x");
    expect(sentHeaders().has("Authorization")).toBe(false);
  });

  it("sends the bearer token when signed in", async () => {
    startSession("abc");
    fetchMock.mockResolvedValue(reply(200));
    await request("/x");
    expect(sentHeaders().get("Authorization")).toBe("Bearer abc");
  });

  it("ends the session on 401 and reports the status", async () => {
    startSession("abc");
    fetchMock.mockResolvedValue(reply(401));
    await expect(request("/x")).rejects.toMatchObject({ status: 401 });
    await expect(request("/x")).rejects.toBeInstanceOf(ApiError);
    expect(sessionToken.value).toBeNull();
  });

  it.each([403, 404, 500])("keeps the session on %i", async (status) => {
    startSession("abc");
    fetchMock.mockResolvedValue(reply(status));
    await expect(request("/x")).rejects.toThrow();
    expect(sessionToken.value).toBe("abc");
  });

  it("a late 401 for an old token keeps the new session", async () => {
    startSession("old");
    fetchMock.mockImplementation(async () => {
      startSession("new");
      return reply(401);
    });
    await expect(request("/x")).rejects.toThrow();
    expect(sessionToken.value).toBe("new");
  });
});
