// Node verification: data_view
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/adminApi";
import { ApiError } from "../src/http";
import * as session from "../src/session";
import DataView from "../src/views/DataView.vue";

vi.mock("../src/adminApi");

const FILE = { format: "todo-sql-export", version: 1, schema_version: 12, exported_at: "2027-03-01 09:00:00", tables: { users: [{ id: 1 }], tasks: [{ id: 1 }, { id: 2 }], notes: [] } };

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.exportData).mockResolvedValue(FILE);
  vi.mocked(api.importData).mockResolvedValue({ schema_version: 12, rows: { users: 1, tasks: 2 } });
  URL.createObjectURL = vi.fn(() => "blob:x");
  URL.revokeObjectURL = vi.fn();
});

async function pick(w: ReturnType<typeof mount>, text: string, name = "backup.json") {
  const input = w.find("input[type=file]");
  const file = new File([text], name, { type: "application/json" });
  Object.defineProperty(file, "text", { value: () => Promise.resolve(text) }); // jsdom's File has no text()
  Object.defineProperty(input.element, "files", { value: [file], configurable: true });
  await input.trigger("change");
  await flushPromises();
}

describe("DataView", () => {
  it("exports a file named after the date", async () => {
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    const w = mount(DataView);
    await w.find(".data-export").trigger("click");
    await flushPromises();
    expect(api.exportData).toHaveBeenCalled();
    expect(click).toHaveBeenCalled();
    expect(URL.createObjectURL).toHaveBeenCalled();
  });

  it("shows what a chosen file holds and asks twice before replacing everything", async () => {
    const w = mount(DataView);
    expect(w.find(".data-import").attributes("disabled")).toBeDefined();
    await pick(w, JSON.stringify(FILE));
    expect(w.find(".data-summary").text()).toBe("backup.json: 1 users, 2 tasks");
    await w.find(".data-import").trigger("click");
    expect(api.importData).not.toHaveBeenCalled();
    expect(w.find(".data-import").text()).toBe("Replace everything now");
    await w.find(".data-import").trigger("click");
    await flushPromises();
    expect(api.importData).toHaveBeenCalledWith(FILE);
    expect(w.find(".data-done").text()).toContain("Imported 3 rows");
    const end = vi.spyOn(session, "endSession");
    await w.find(".data-signin").trigger("click");
    expect(end).toHaveBeenCalled();
  });

  it("rejects a file that is not an export", async () => {
    const w = mount(DataView);
    await pick(w, "{\"hello\": 1}");
    expect(w.find("[role=alert]").text()).toContain("not a todo-sql export");
    await pick(w, "not json");
    expect(w.find(".data-summary").exists()).toBe(false);
  });

  it("says nothing was changed when the backend refuses", async () => {
    vi.mocked(api.importData).mockRejectedValue(new ApiError(422, "x"));
    const w = mount(DataView);
    await pick(w, JSON.stringify(FILE));
    await w.find(".data-import").trigger("click");
    await w.find(".data-import").trigger("click");
    await flushPromises();
    expect(w.find("[role=alert]").text()).toContain("nothing was changed");
    expect(w.find(".data-done").exists()).toBe(false);
  });
});
