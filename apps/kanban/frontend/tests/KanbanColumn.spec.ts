import { describe, it, expect, vi } from "vitest";
import { mount } from "@vue/test-utils";
import KanbanColumn from "../src/components/KanbanColumn.vue";
import type { Card, KanbanStatus } from "../src/api";

vi.mock("../src/api", () => ({}));

const makeCard = (id: number, status: KanbanStatus = "backlog"): Card => ({
  id,
  title: `Card ${id}`,
  description: "",
  status,
  position: 0,
  created_at: "2026-08-02T00:00:00",
});

describe("KanbanColumn", () => {
  it("renders column title", () => {
    const wrapper = mount(KanbanColumn, {
      props: { title: "Backlog", status: "backlog", cards: [] },
    });
    expect(wrapper.text()).toContain("Backlog");
  });

  it("shows empty state message when no cards", () => {
    const wrapper = mount(KanbanColumn, {
      props: { title: "Backlog", status: "backlog", cards: [] },
    });
    expect(wrapper.text()).toContain("No cards");
  });

  it("renders all cards passed via prop", () => {
    const cards = [makeCard(1), makeCard(2), makeCard(3)];
    const wrapper = mount(KanbanColumn, {
      props: { title: "Backlog", status: "backlog", cards },
    });
    expect(wrapper.text()).toContain("Card 1");
    expect(wrapper.text()).toContain("Card 2");
    expect(wrapper.text()).toContain("Card 3");
  });

  it("displays card count", () => {
    const cards = [makeCard(1), makeCard(2)];
    const wrapper = mount(KanbanColumn, {
      props: { title: "Backlog", status: "backlog", cards },
    });
    expect(wrapper.text()).toMatch(/\(2\)/);
  });

  it("forwards delete event from KanbanCard", async () => {
    const cards = [makeCard(1)];
    const wrapper = mount(KanbanColumn, {
      props: { title: "Backlog", status: "backlog", cards },
    });
    const cardComponent = wrapper.findComponent({ name: "KanbanCard" });
    await cardComponent.vm.$emit("delete", 1);
    const emitted = wrapper.emitted("delete");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe(1);
  });

  it("forwards move event from KanbanCard with id and status", async () => {
    const cards = [makeCard(1)];
    const wrapper = mount(KanbanColumn, {
      props: { title: "Backlog", status: "backlog", cards },
    });
    const cardComponent = wrapper.findComponent({ name: "KanbanCard" });
    await cardComponent.vm.$emit("move", 1, "done");
    const emitted = wrapper.emitted("move");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toBe(1);
    expect(emitted![0][1]).toBe("done");
  });
});
