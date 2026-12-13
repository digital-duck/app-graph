// Node verification: users_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/authApi";
import { ApiError } from "../src/http";
import UsersView from "../src/views/UsersView.vue";

vi.mock("../src/authApi");

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listUsers).mockResolvedValue([{ id: 1, email: "ada@b.co", is_admin: true, deleted: false }]);
  vi.mocked(api.register).mockResolvedValue({ id: 2, email: "bob@b.co", is_admin: false, deleted: false });
  vi.mocked(api.updateUser).mockResolvedValue({ id: 1, email: "ada2@b.co", is_admin: true, deleted: false });
  vi.mocked(api.deleteUser).mockResolvedValue({ id: 2, email: "bob@b.co", is_admin: false, deleted: true });
  vi.mocked(api.restoreUser).mockResolvedValue({ id: 2, email: "bob@b.co", is_admin: false, deleted: false });
});

async function add() {
  const w = mount(UsersView);
  await flushPromises();
  await w.find(".user-new").trigger("click");
  await w.find("form.user-add input[type=email]").setValue("bob@b.co");
  await w.find("form.user-add input[type=password]").setValue("correct horse");
  await w.find("form.user-add").trigger("submit");
  await flushPromises();
  return w;
}

describe("UsersView", () => {
  it("the search form has the words box, the Search button below it, and the filters below the button", async () => {
    const w = mount(UsersView);
    await flushPromises();
    const form = w.find("form.search-form");
    const kids = form.element.children;
    expect(Array.from(kids).map((k) => k.className.split(" ")[0])).toEqual(["search-row", "button-primary", "filter-row"]);
    const row = form.find(".search-row");
    expect(row.find("label.search-words input[name=q]").exists()).toBe(true);
    const button = form.find("button[type=submit]");
    expect(kids[1]).toBe(button.element);
    expect(button.classes()).toEqual(expect.arrayContaining(["button-primary", "search-button"]));
    expect(button.find("span.btn-icon").text()).toBe("🔍");
    expect(button.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(button.find("span.btn-label").text()).toBe("Search");
    const filters = form.find(".filter-row");
    expect(filters.find("button").exists()).toBe(false);
    expect(filters.find("select[name=status]").exists()).toBe(true);
    expect(filters.find("select[name=admin]").exists()).toBe(true);
  });

  it("lists accounts and adds one", async () => {
    const w = await add();
    expect(api.register).toHaveBeenCalledWith("bob@b.co", "correct horse");
    expect(w.text()).toContain("ada@b.co");
    expect(w.text()).toContain("bob@b.co");
  });

  it("filters the accounts by words, state and role, and counts them", async () => {
    vi.mocked(api.listUsers).mockResolvedValue([
      { id: 1, email: "ada@b.co", is_admin: true, deleted: false },
      { id: 2, email: "bob@b.co", is_admin: false, deleted: false },
      { id: 3, email: "cy@b.co", is_admin: false, deleted: true },
    ]);
    const w = mount(UsersView);
    await flushPromises();
    const rows = () => w.findAll("li.row").map((r) => r.text());
    expect(w.find(".user-count").text()).toBe("3 accounts");
    await w.find("input[name=q]").setValue("BO");
    expect(rows()).toHaveLength(1);
    expect(w.find(".user-count").text()).toBe("1 account");
    await w.find("input[name=q]").setValue("");
    await w.find("select[name=status]").setValue("deleted");
    expect(rows()[0]).toContain("cy@b.co");
    await w.find("select[name=status]").setValue("active");
    await w.find("select[name=admin]").setValue("admin");
    expect(rows()).toHaveLength(1);
    expect(rows()[0]).toContain("ada@b.co");
  });

  it("explains a duplicate", async () => {
    vi.mocked(api.register).mockRejectedValue(new ApiError(409, "x"));
    expect((await add()).find("[role=alert]").text()).toContain("already registered");
  });

  it("edits an account, sending only what changed", async () => {
    const w = mount(UsersView);
    await flushPromises();
    await w.find(".user-edit-button").trigger("click");
    await w.find("input[name=email]").setValue("ada2@b.co");
    await w.find("form.user-edit").trigger("submit");
    await flushPromises();
    expect(api.updateUser).toHaveBeenCalledWith(1, { email: "ada2@b.co" });
    expect(w.text()).toContain("ada2@b.co");
    expect(w.find("form.user-edit").exists()).toBe(false);
  });

  it("asks twice before deleting", async () => {
    vi.mocked(api.listUsers).mockResolvedValue([{ id: 1, email: "ada@b.co", is_admin: true, deleted: false }, { id: 2, email: "bob@b.co", is_admin: false, deleted: false }]);
    const w = mount(UsersView);
    await flushPromises();
    const del = () => w.findAll(".user-delete")[1];
    await del().trigger("click");
    expect(api.deleteUser).not.toHaveBeenCalled();
    await del().trigger("click");
    await flushPromises();
    expect(api.deleteUser).toHaveBeenCalledWith(2);
    expect(w.text()).toContain("bob@b.co");
    expect(w.find(".user-deleted-badge").exists()).toBe(true);
    await w.find(".user-restore").trigger("click");
    await flushPromises();
    expect(api.restoreUser).toHaveBeenCalledWith(2);
    expect(w.find(".user-deleted-badge").exists()).toBe(false);
  });

  it("explains a refused delete", async () => {
    vi.mocked(api.deleteUser).mockRejectedValue(new ApiError(409, "x"));
    const w = mount(UsersView);
    await flushPromises();
    await w.find(".user-delete").trigger("click");
    await w.find(".user-delete").trigger("click");
    await flushPromises();
    expect(w.find("[role=alert]").text()).toContain("last admin");
    expect(w.text()).toContain("ada@b.co");
  });
});
