// Node verification: members_panel
// Edge verification: what each role is offered; calls to the member API
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as auth from "../src/authApi";
import MembersPanel from "../src/components/MembersPanel.vue";
import { ApiError } from "../src/http";
import * as api from "../src/projectsApi";
import type { Role } from "../src/projectsApi";

vi.mock("../src/authApi");
vi.mock("../src/projectsApi", async (original) => ({
  ...(await original<object>()),
  listMembers: vi.fn(),
  addMember: vi.fn(),
  setMemberRole: vi.fn(),
  removeMember: vi.fn(),
}));

const members = [
  { user_id: 1, email: "ada@b.co", role: "owner" as const },
  { user_id: 2, email: "bob@b.co", role: "member" as const },
];

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listMembers).mockResolvedValue(members);
  vi.mocked(api.addMember).mockResolvedValue(members[1]);
  vi.mocked(api.removeMember).mockResolvedValue(undefined);
});

async function mounted(role: Role, me: number) {
  vi.mocked(auth.fetchCurrentUser).mockResolvedValue({ id: me, email: "x@b.co", is_admin: false, deleted: false });
  const w = mount(MembersPanel, { props: { projectId: 7, role } });
  await flushPromises();
  return w;
}

describe("MembersPanel", () => {
  it("a viewer sees the members and may only leave", async () => {
    const w = await mounted("viewer", 2);
    expect(w.text()).toContain("ada@b.co");
    expect(w.find("form").exists()).toBe(false);
    expect(w.findAll("select")).toHaveLength(0);
    expect(w.findAll("button").map((b) => b.text())).toEqual(["Leave"]);
  });

  it("a manager cannot touch the owner or grant ownership", async () => {
    const w = await mounted("manager", 3);
    expect(w.findAll(".row")[0].find("select").exists()).toBe(false);
    expect(w.findAll(".row")[1].findAll("option").map((o) => o.text())).toEqual(["manager", "member", "viewer"]);
  });

  it("adds a member by email", async () => {
    const w = await mounted("owner", 1);
    await w.find("input[type=email]").setValue("cat@b.co");
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(api.addMember).toHaveBeenCalledWith(7, "cat@b.co", "member");
    expect(w.emitted("updated")).toHaveLength(1);
  });

  it("explains an unknown email", async () => {
    vi.mocked(api.addMember).mockRejectedValue(new ApiError(404, "x"));
    const w = await mounted("owner", 1);
    await w.find("input[type=email]").setValue("no@b.co");
    await w.find("form").trigger("submit");
    await flushPromises();
    expect(w.find("[role=alert]").text()).toContain("no account");
  });

  it("changes a role, and puts it back when refused", async () => {
    vi.mocked(api.setMemberRole).mockRejectedValue(new ApiError(409, "x"));
    const w = await mounted("owner", 1);
    const select = w.findAll(".row")[0].find("select");
    await select.setValue("viewer");
    await flushPromises();
    expect(api.setMemberRole).toHaveBeenCalledWith(7, 1, "viewer");
    expect((select.element as HTMLSelectElement).value).toBe("owner");
  });

  it("leaving tells the parent", async () => {
    const w = await mounted("member", 2);
    await w.find("button").trigger("click");
    await flushPromises();
    expect(api.removeMember).toHaveBeenCalledWith(7, 2);
    expect(w.emitted("left")).toHaveLength(1);
  });
});
