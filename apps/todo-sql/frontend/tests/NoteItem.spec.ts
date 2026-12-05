// Node verification: note_item
import { mount } from "@vue/test-utils";
import CommentThread from "../src/components/CommentThread.vue";
import { describe, expect, it } from "vitest";
import ContactLinks from "../src/components/ContactLinks.vue";
import NoteItem from "../src/components/NoteItem.vue";
import { note } from "./factory";

const mounted = (over = {}) => mount(NoteItem, { props: { note: note(over) } });

describe("NoteItem", () => {
  it("opens and closes the note's contacts", async () => {
    const w = mount(NoteItem, { props: { note: note({ id: 9 }) }, global: { stubs: { ContactLinks: true } } });
    expect(w.findComponent(ContactLinks).exists()).toBe(false);
    await w.find(".note-contacts").trigger("click");
    expect(w.findComponent(ContactLinks).props("path")).toBe("/notes/9/contacts");
    await w.find(".note-contacts").trigger("click");
    expect(w.findComponent(ContactLinks).exists()).toBe(false);
  });

  it("opens and closes the note's comments", async () => {
    const w = mount(NoteItem, { props: { note: note({ id: 9 }) }, global: { stubs: { CommentThread: true } } });
    expect(w.findComponent(CommentThread).exists()).toBe(false);
    await w.find(".note-discuss").trigger("click");
    expect(w.findComponent(CommentThread).props("path")).toBe("/notes/9/comments");
    expect(w.find(".note-discuss").text()).toBe("Hide comments");
    await w.find(".note-discuss").trigger("click");
    expect(w.findComponent(CommentThread).exists()).toBe(false);
  });

  it("shows the kind, title, scope and tags", () => {
    const w = mounted({ kind: "book", title: "Dune", author: "Frank Herbert", tags: ["scifi"], body: "ch 1" });
    expect(w.find(".note-kind").text()).toBe("Book");
    expect(w.find(".note-title").text()).toBe("Dune");
    expect(w.find(".note-author").text()).toContain("Frank Herbert");
    expect(w.find(".note-scope").text()).toBe("Personal");
    expect(w.find(".note-body").text()).toBe("ch 1");
    expect(w.findAll(".tag").map((t) => t.text())).toEqual(["scifi"]);
    expect(w.find("a").exists()).toBe(false);
  });

  it("makes a web address a safe link that names its site", () => {
    const w = mounted({ kind: "video", url: "https://video.example.com/watch?v=1" });
    const a = w.find("a.note-link");
    expect([a.attributes("href"), a.attributes("target"), a.attributes("rel")]).toEqual(["https://video.example.com/watch?v=1", "_blank", "noopener noreferrer"]);
    expect(w.find(".note-host").text()).toBe("video.example.com");
  });

  it("never makes a link of anything but http or https", () => {
    expect(mounted({ url: "javascript:alert(1)" }).find("a").exists()).toBe(false);
  });

  it("names the project and the author of a project note", () => {
    const w = mounted({ project_id: 2, project_name: "Apollo", owner_email: "sue@b.co" });
    expect(w.find(".note-meta").text()).toBe("Apollo · sue@b.co");
  });

  it("offers edit and delete only to those who may change it", async () => {
    const w = mounted();
    await w.find(".note-edit").trigger("click");
    await w.find(".note-delete").trigger("click");
    expect(w.emitted("edit")![0][0]).toMatchObject({ id: 1 });
    expect(w.emitted("remove")![0][0]).toMatchObject({ id: 1 });
    expect(w.find(".note-delete").attributes("aria-label")).toBe("Delete A note");
    expect(mounted({ can_edit: false }).find(".actions").exists()).toBe(false);
  });
});
