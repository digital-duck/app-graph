import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import ItemDashboard from "../src/components/ItemDashboard.vue";
import type { ItemPublic, ItemsPublic } from "../src/api";

const mockItems: ItemPublic[] = [
  { id: "id-1", title: "Item A", owner_id: "u1" },
  { id: "id-2", title: "Item B", owner_id: "u1" },
];
const emptyResponse: ItemsPublic = { data: [], count: 0 };
const filledResponse: ItemsPublic = { data: mockItems, count: 2 };

vi.mock("../src/api", () => ({
  getItems: vi.fn(),
  createItem: vi.fn(),
  updateItem: vi.fn(),
  deleteItem: vi.fn(),
}));

vi.mock("../src/auth", () => ({
  useAuth: vi.fn(() => ({
    token: { value: "test-token" },
    isLoggedIn: { value: true },
    logout: vi.fn(),
    login: vi.fn(),
    fetchCurrentUser: vi.fn(),
    currentUser: { value: null },
  })),
}));

describe("ItemDashboard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("calls getItems on mount", async () => {
    const { getItems } = await import("../src/api");
    vi.mocked(getItems).mockResolvedValue(emptyResponse);

    mount(ItemDashboard);
    await new Promise((r) => setTimeout(r, 0));
    expect(getItems).toHaveBeenCalledWith("test-token", undefined, undefined);
  });

  it("renders items from getItems response", async () => {
    const { getItems } = await import("../src/api");
    vi.mocked(getItems).mockResolvedValue(filledResponse);

    const wrapper = mount(ItemDashboard);
    await new Promise((r) => setTimeout(r, 0));
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).toContain("Item A");
    expect(wrapper.text()).toContain("Item B");
  });

  it("shows New Item button", async () => {
    const { getItems } = await import("../src/api");
    vi.mocked(getItems).mockResolvedValue(emptyResponse);
    const wrapper = mount(ItemDashboard);
    const buttons = wrapper.findAll("button");
    expect(buttons.some((b) => b.text().toLowerCase().includes("new") || b.text().toLowerCase().includes("item"))).toBe(true);
  });

  it("calls deleteItem and reloads on delete event", async () => {
    const { getItems, deleteItem } = await import("../src/api");
    vi.mocked(getItems).mockResolvedValue(filledResponse);
    vi.mocked(deleteItem).mockResolvedValue({ message: "deleted" });

    const wrapper = mount(ItemDashboard);
    await new Promise((r) => setTimeout(r, 0));
    await wrapper.vm.$nextTick();

    // Simulate delete event from ItemList
    await (wrapper.vm as any).handleDelete("id-1");
    expect(deleteItem).toHaveBeenCalledWith("test-token", "id-1");
    expect(getItems).toHaveBeenCalledTimes(2); // once on mount, once after delete
  });

  it("calls logout from auth_store on logout button", async () => {
    const { getItems } = await import("../src/api");
    vi.mocked(getItems).mockResolvedValue(emptyResponse);
    const { useAuth } = await import("../src/auth");
    const mockLogout = vi.fn();
    vi.mocked(useAuth).mockReturnValue({
      token: { value: "tok" } as any,
      isLoggedIn: { value: true } as any,
      logout: mockLogout,
      login: vi.fn(),
      fetchCurrentUser: vi.fn(),
      currentUser: { value: null } as any,
    });

    const wrapper = mount(ItemDashboard);
    await new Promise((r) => setTimeout(r, 0));
    const logoutBtn = wrapper.findAll("button").find((b) => b.text().toLowerCase().includes("logout"));
    await logoutBtn?.trigger("click");
    expect(mockLogout).toHaveBeenCalled();
  });
});
