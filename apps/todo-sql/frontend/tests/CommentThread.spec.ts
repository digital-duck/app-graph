// Node verification: comment_thread
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/commentsApi";
import CommentThread from "../src/components/CommentThread.vue";

vi.mock("../src/commentsApi", async (original) => ({ ...(await original<object>()), listComments: vi.fn(), addComment: vi.fn(), deleteComment: vi.fn() }));

const comment = (id: number, body: string, can_delete = true) => ({ id, author_id: 1, author_email: "a@b.co", body, created_at: "2027-03-01 09:00:00", can_delete });

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listComments).mockResolvedValue({ can_write: true, items: [comment(1, "first"), comment(2, "second", false)] });
  vi.mocked(api.addComment).mockResolvedValue(comment(3, "third"));
  vi.mocked(api.deleteComment).mockResolvedValue(undefined);
});

async function mounted(path = "/notes/9/comments") {
  const w = mount(CommentThread, { props: { path } });
  await flushPromises();
  return w;
}
const bodies = (w: Awaited<ReturnType<typeof mounted>>) => w.findAll(".comment-body").map((c) => c.text());

describe("CommentThread", () => {
  it("shows the thread, with delete only where allowed", async () => {
    const w = await mounted();
    expect(api.listComments).toHaveBeenCalledWith("/notes/9/comments");
    expect(bodies(w)).toEqual(["first", "second"]);
    expect(w.find(".comment-meta").text()).toContain("a@b.co");
    expect(w.findAll(".comment-delete")).toHaveLength(1);
  });

  it("adds a comment, trimmed, and reports the change", async () => {
    const w = await mounted();
    expect(w.find(".comment-add").attributes("disabled")).toBeDefined();
    await w.find("textarea[name=comment]").setValue("  third ");
    await w.find(".comment-form").trigger("submit");
    await flushPromises();
    expect(api.addComment).toHaveBeenCalledWith("/notes/9/comments", "third");
    expect(bodies(w)).toEqual(["first", "second", "third"]);
    expect((w.find("textarea").element as HTMLTextAreaElement).value).toBe("");
    expect(w.emitted("changed")).toHaveLength(1);
  });

  it("deletes a comment and reports the change", async () => {
    const w = await mounted();
    await w.find(".comment-delete").trigger("click");
    await flushPromises();
    expect(api.deleteComment).toHaveBeenCalledWith("/notes/9/comments", 1);
    expect(bodies(w)).toEqual(["second"]);
    expect(w.emitted("changed")).toHaveLength(1);
  });

  it("offers no form to someone who may not write", async () => {
    vi.mocked(api.listComments).mockResolvedValue({ can_write: false, items: [] });
    const w = await mounted();
    expect(w.find(".comment-form").exists()).toBe(false);
    expect(w.find(".comment-empty").text()).toBe("No comments yet.");
  });

  it("keeps what was typed when adding fails", async () => {
    vi.mocked(api.addComment).mockRejectedValue(new Error("x"));
    const w = await mounted();
    await w.find("textarea").setValue("keep me");
    await w.find(".comment-form").trigger("submit");
    await flushPromises();
    expect(w.find("[role=alert]").text()).toBe("Could not add the comment.");
    expect((w.find("textarea").element as HTMLTextAreaElement).value).toBe("keep me");
    expect(w.emitted("changed")).toBeUndefined();
  });

  it("explains a failed load, and follows its address", async () => {
    vi.mocked(api.listComments).mockRejectedValueOnce(new Error("x"));
    const w = await mounted();
    expect(w.find("[role=alert]").text()).toBe("Could not load the comments.");
    await w.setProps({ path: "/notes/10/comments" });
    await flushPromises();
    expect(api.listComments).toHaveBeenLastCalledWith("/notes/10/comments");
    expect(w.find("[role=alert]").exists()).toBe(false);
  });
});
