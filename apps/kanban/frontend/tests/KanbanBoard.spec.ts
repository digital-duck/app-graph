import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import KanbanBoard from "../src/components/KanbanBoard.vue";
import { getBoard, moveCard, deleteCard, type BoardView, type Card } from "../src/api";

vi.mock("../src/api", () => ({
  getBoard: vi.fn(),
  getCards: vi.fn(),
  createCard: vi.fn(),
  moveCard: vi.fn(),
  deleteCard: vi.fn(),
}));

const mockBoard: BoardView = {
  backlog: [
    { id: 1, title: "B1", description: "", status: "backlog", position: 0, created_at: "2026-08-02T00:00:00" },
  ],
  in_progress: [],
  done: [],
};

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(getBoard).mockResolvedValue(mockBoard);
  vi.mocked(moveCard).mockResolvedValue({ ...mockBoard.backlog[0], status: "done" });
  vi.mocked(deleteCard).mockResolvedValue(undefined);
});

describe("KanbanBoard", () => {
  it("calls getBoard on mount", async () => {
    mount(KanbanBoard);
    await flushPromises();
    expect(vi.mocked(getBoard)).toHaveBeenCalledOnce();
  });

  it("renders KanbanColumn for each status", async () => {
    const wrapper = mount(KanbanBoard);
    await flushPromises();
    const columns = wrapper.findAllComponents({ name: "KanbanColumn" });
    expect(columns).toHaveLength(3);
  });

  it("passes correct cards to backlog column", async () => {
    const wrapper = mount(KanbanBoard);
    await flushPromises();
    const columns = wrapper.findAllComponents({ name: "KanbanColumn" });
    const backlogCol = columns.find((c) => c.props("status") === "backlog");
    expect(backlogCol).toBeTruthy();
    const cards = backlogCol!.props("cards") as { id: number }[];
    expect(cards.some((c) => c.id === 1)).toBe(true);
  });

  it("calls moveCard and reloads board on move event", async () => {
    const afterMove = { ...mockBoard, backlog: [], done: [mockBoard.backlog[0]] };
    vi.mocked(getBoard)
      .mockResolvedValueOnce(mockBoard)
      .mockResolvedValueOnce(afterMove);

    const wrapper = mount(KanbanBoard);
    await flushPromises();

    const column = wrapper.findComponent({ name: "KanbanColumn" });
    await column.vm.$emit("move", 1, "done");
    await flushPromises();

    expect(vi.mocked(moveCard)).toHaveBeenCalledWith(1, { status: "done" });
    expect(vi.mocked(getBoard)).toHaveBeenCalledTimes(2);
  });

  it("calls deleteCard and reloads board on delete event", async () => {
    const afterDelete: BoardView = { backlog: [], in_progress: [], done: [] };
    vi.mocked(getBoard)
      .mockResolvedValueOnce(mockBoard)
      .mockResolvedValueOnce(afterDelete);

    const wrapper = mount(KanbanBoard);
    await flushPromises();

    const column = wrapper.findComponent({ name: "KanbanColumn" });
    await column.vm.$emit("delete", 1);
    await flushPromises();

    expect(vi.mocked(deleteCard)).toHaveBeenCalledWith(1);
    expect(vi.mocked(getBoard)).toHaveBeenCalledTimes(2);
  });

  it("reloads board when CardForm emits created", async () => {
    const newCard: Card = { id: 2, title: "New", description: "", status: "backlog", position: 0, created_at: "" };
    const afterCreate = { ...mockBoard, backlog: [...mockBoard.backlog, newCard] };
    vi.mocked(getBoard)
      .mockResolvedValueOnce(mockBoard)
      .mockResolvedValueOnce(afterCreate);

    const wrapper = mount(KanbanBoard);
    await flushPromises();

    const form = wrapper.findComponent({ name: "CardForm" });
    await form.vm.$emit("created", newCard);
    await flushPromises();

    expect(vi.mocked(getBoard)).toHaveBeenCalledTimes(2);
  });
});
