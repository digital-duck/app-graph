// Node verification: note_form
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import NoteForm from "../src/components/NoteForm.vue";
import { note } from "./factory";

const projects = [{ id: 7, name: "Apollo" }] as never;

describe("NoteForm", () => {
  it("adds a personal note by default, tidying what was typed", async () => {
    const w = mount(NoteForm, { props: { projects } });
    await w.find("select[name=kind]").setValue("video");
    await w.find("input[name=title]").setValue("  Great talk ");
    await w.find("input[name=url]").setValue(" https://v.example.com/1 ");
    await w.find("textarea[name=body]").setValue("watch at 12:00");
    await w.find("input[name=tags]").setValue("talk, , rust ,");
    await w.find("form").trigger("submit");
    expect(w.emitted("save")![0][0]).toEqual({ title: "Great talk", kind: "video", body: "watch at 12:00", url: "https://v.example.com/1", author: "", tags: ["talk", "rust"], projectId: null });
  });

  it("offers personal and the given projects, and can pick one", async () => {
    const w = mount(NoteForm, { props: { projects } });
    expect(w.findAll("select[name=project] option").map((o) => o.text())).toEqual(["Personal (only me)", "Apollo"]);
    await w.find("input[name=title]").setValue("x");
    await w.findAll("select[name=project] option")[1].setValue();
    await w.find("form").trigger("submit");
    expect((w.emitted("save")![0][0] as { projectId: number }).projectId).toBe(7);
  });

  it("a blank address is sent as null, and a blank title is not sent", async () => {
    const w = mount(NoteForm, { props: { projects } });
    await w.find("form").trigger("submit");
    expect(w.emitted("save")).toBeUndefined();
    await w.find("input[name=title]").setValue("x");
    await w.find("input[name=url]").setValue("   ");
    await w.find("form").trigger("submit");
    expect((w.emitted("save")![0][0] as { url: null }).url).toBeNull();
  });

  it("edits an existing note: filled in, no project choice, says Save", async () => {
    const n = note({ title: "Old", kind: "book", author: "Ann", url: "https://b.example.com", body: "text", tags: ["a", "b"], project_id: 7 });
    const w = mount(NoteForm, { props: { note: n, projects } });
    expect((w.find("input[name=title]").element as HTMLInputElement).value).toBe("Old");
    expect((w.find("input[name=tags]").element as HTMLInputElement).value).toBe("a, b");
    expect(w.find("select[name=project]").exists()).toBe(false);
    expect(w.find("button[type=submit]").text()).toBe("Save");
    await w.find("form").trigger("submit");
    expect(w.emitted("save")![0][0]).toEqual({ title: "Old", kind: "book", body: "text", url: "https://b.example.com", author: "Ann", tags: ["a", "b"], projectId: 7 });
  });

  it("cancels", async () => {
    const w = mount(NoteForm, { props: { projects } });
    await w.find(".note-cancel").trigger("click");
    expect(w.emitted("cancel")).toHaveLength(1);
  });
});
