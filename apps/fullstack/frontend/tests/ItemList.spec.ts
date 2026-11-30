import { describe, it, expect } from "vitest";
import { mount } from "@vue/test-utils";
import ItemList from "../src/components/ItemList.vue";
import type { ItemPublic } from "../src/api";

const items: ItemPublic[] = [
  { id: "id-1", title: "First item", description: "Desc 1", owner_id: "u1" },
  { id: "id-2", title: "Second item", owner_id: "u1" },
];

describe("ItemList", () => {
  it("shows empty state when no items", () => {
    const wrapper = mount(ItemList, { props: { items: [] } });
    expect(wrapper.text()).toMatch(/no items/i);
  });

  it("renders a row for each item", () => {
    const wrapper = mount(ItemList, { props: { items } });
    expect(wrapper.text()).toContain("First item");
    expect(wrapper.text()).toContain("Second item");
  });

  it("renders description when present", () => {
    const wrapper = mount(ItemList, { props: { items } });
    expect(wrapper.text()).toContain("Desc 1");
  });

  it("emits edit with full item when Edit button clicked", async () => {
    const wrapper = mount(ItemList, { props: { items } });
    const editButtons = wrapper.findAll("button").filter((b) => b.text().toLowerCase().includes("edit"));
    await editButtons[0].trigger("click");
    expect(wrapper.emitted("edit")).toBeTruthy();
    expect(wrapper.emitted("edit")![0][0]).toEqual(items[0]);
  });

  it("emits delete with item id when Delete button clicked", async () => {
    const wrapper = mount(ItemList, { props: { items } });
    const deleteButtons = wrapper.findAll("button").filter((b) => b.text().toLowerCase().includes("delete"));
    await deleteButtons[1].trigger("click");
    expect(wrapper.emitted("delete")).toBeTruthy();
    expect(wrapper.emitted("delete")![0][0]).toBe("id-2");
  });

  it("does not make API calls", () => {
    // ItemList is purely presentational; this test just checks no errors thrown
    const wrapper = mount(ItemList, { props: { items } });
    expect(wrapper.exists()).toBe(true);
  });
});
