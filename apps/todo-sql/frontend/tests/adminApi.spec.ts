// Node verification: admin_api
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/adminApi";
import * as http from "../src/http";

vi.mock("../src/http", async (original) => ({ ...(await original<object>()), request: vi.fn() }));

beforeEach(() => vi.clearAllMocks());

describe("adminApi", () => {
  it("exports with GET /admin/export", async () => {
    vi.mocked(http.request).mockResolvedValue({ tables: {} });
    await api.exportData();
    expect(http.request).toHaveBeenCalledWith("/admin/export");
  });

  it("imports by POSTing the file unchanged", async () => {
    const data = { format: "todo-sql-export", version: 1, schema_version: 12, exported_at: "", tables: { users: [] } };
    await api.importData(data);
    expect(http.request).toHaveBeenCalledWith("/admin/import", { method: "POST", body: JSON.stringify(data) });
  });
});
