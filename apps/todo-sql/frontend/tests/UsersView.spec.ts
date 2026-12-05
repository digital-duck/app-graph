// Node verification: users_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/authApi";
import { ApiError } from "../src/http";
import UsersView from "../src/views/UsersView.vue";

vi.mock("../src/authApi");

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listUsers).mockResolvedValue([{ id: 1, email: "ada@b.co", is_admin: true }]);
  vi.mocked(api.register).mockResolvedValue({ id: 2, email: "bob@b.co", is_admin: false });
});

async function add() {
  const w = mount(UsersView);
  await flushPromises();
  await w.find("input[type=email]").setValue("bob@b.co");
  await w.find("input[type=password]").setValue("correct horse");
  await w.find("form").trigger("submit");
  await flushPromises();
  return w;
}

describe("UsersView", () => {
  it("lists accounts and adds one", async () => {
    const w = await add();
    expect(api.register).toHaveBeenCalledWith("bob@b.co", "correct horse");
    expect(w.text()).toContain("ada@b.co");
    expect(w.text()).toContain("bob@b.co");
  });

  it("explains a duplicate", async () => {
    vi.mocked(api.register).mockRejectedValue(new ApiError(409, "x"));
    expect((await add()).find("[role=alert]").text()).toContain("already registered");
  });
});
