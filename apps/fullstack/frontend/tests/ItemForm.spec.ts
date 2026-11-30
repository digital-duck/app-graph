import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { mount } from "@vue/test-utils";
import ItemForm from "../src/components/ItemForm.vue";
import type { ItemPublic } from "../src/api";

vi.mock("../src/api", () => ({
  createItem: vi.fn(),
  updateItem: vi.fn(),
}));

vi.mock("../src/auth", () => ({
  useAuth: () => ({
    token: { value: "test-token" },
    isLoggedIn: { value: true },
    login: vi.fn(),
    logout: vi.fn(),
    fetchCurrentUser: vi.fn(),
    currentUser: { value: null },
  }),
}));

const mockItem: ItemPublic = {
  id: "item-uuid-1",
  title: "Existing title",
  description: "Existing desc",
  owner_id: "user-uuid",
};

afterEach(() => { vi.clearAllMocks(); });

describe("ItemForm — create mode (item=null)", () => {
  it("renders title and description inputs", () => {
    const wrapper = mount(ItemForm, { props: { item: null } });
    expect(wrapper.find("input").exists()).toBe(true);
  });

  it("calls createItem on submit and emits saved", async () => {
    const { createItem } = await import("../src/api");
    const created: ItemPublic = { id: "new-uuid", title: "New", owner_id: "u" };
    vi.mocked(createItem).mockResolvedValue(created);

    const wrapper = mount(ItemForm, { props: { item: null } });
    const inputs = wrapper.findAll("input");
    await inputs[0].setValue("New");
    await wrapper.find("form").trigger("submit.prevent");
    await wrapper.vm.$nextTick();

    expect(createItem).toHaveBeenCalledWith("test-token", "New", undefined);
    expect(wrapper.emitted("saved")).toBeTruthy();
    expect(wrapper.emitted("saved")![0][0]).toEqual(created);
  });

  it("shows error when title is empty", async () => {
    const wrapper = mount(ItemForm, { props: { item: null } });
    await wrapper.find("form").trigger("submit.prevent");
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).toMatch(/title|required/i);
    const { createItem } = await import("../src/api");
    expect(createItem).not.toHaveBeenCalled();
  });

  it("emits cancelled on cancel button click", async () => {
    const wrapper = mount(ItemForm, { props: { item: null } });
    const cancel = wrapper.findAll("button").find((b) => b.text().toLowerCase().includes("cancel"));
    await cancel?.trigger("click");
    expect(wrapper.emitted("cancelled")).toBeTruthy();
  });
});

describe("ItemForm — edit mode (item=ItemPublic)", () => {
  it("pre-populates fields from item prop", async () => {
    const wrapper = mount(ItemForm, { props: { item: mockItem } });
    await wrapper.vm.$nextTick();
    const inputs = wrapper.findAll("input");
    expect((inputs[0].element as HTMLInputElement).value).toBe("Existing title");
  });

  it("calls updateItem on submit and emits saved", async () => {
    const { updateItem } = await import("../src/api");
    const updated: ItemPublic = { ...mockItem, title: "Updated" };
    vi.mocked(updateItem).mockResolvedValue(updated);

    const wrapper = mount(ItemForm, { props: { item: mockItem } });
    await wrapper.vm.$nextTick();
    const inputs = wrapper.findAll("input");
    await inputs[0].setValue("Updated");
    await wrapper.find("form").trigger("submit.prevent");
    await wrapper.vm.$nextTick();

    expect(updateItem).toHaveBeenCalledWith("test-token", "item-uuid-1", expect.objectContaining({ title: "Updated" }));
    expect(wrapper.emitted("saved")).toBeTruthy();
  });
});
