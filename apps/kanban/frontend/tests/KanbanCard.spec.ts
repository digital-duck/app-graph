import { describe, it, expect, vi } from "vitest";
import { mount } from "@vue/test-utils";
import KanbanCard from "../src/components/KanbanCard.vue";

vi.mock("../src/api", () => ({}));

const card = {
  id: 1,
  title: "Write tests",
  description: "All of them",
  status: "backlog" as const,
  position: 0,
  created_at: "2026-08-02T00:00:00",
};

describe("KanbanCard", () => {
  it("renders title", () => {
    const wrapper = mount(KanbanCard, { props: { card } });
    expect(wrapper.text()).toContain("Write tests");
  });

  it("renders description when present", () => {
    const wrapper = mount(KanbanCard, { props: { card } });
    expect(wrapper.text()).toContain("All of them");
  });

  it("does not render description paragraph when empty", () => {
    const noDesc = { ...card, description: "" };
    const wrapper = mount(KanbanCard, { props: { card: noDesc } });
    expect(wrapper.find("p").exists()).toBe(false);
  });

  it("emits delete with card id when Delete clicked", async () => {
    const wrapper = mount(KanbanCard, { props: { card } });
    await wrapper.find("button").trigger("click");
    const emitted = wrapper.emitted("delete");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe(1);
  });

  it("emits move with id and new status when StatusSelect changes", async () => {
    const wrapper = mount(KanbanCard, { props: { card } });
    const select = wrapper.findComponent({ name: "StatusSelect" });
    await select.vm.$emit("update:modelValue", "done");
    const emitted = wrapper.emitted("move");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe(1);
    expect(emitted![0][1]).toBe("done");
  });
});
