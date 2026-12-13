// Node verification: contact_form
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import ContactForm from "../src/components/ContactForm.vue";
import { contact } from "./factory";

const projects = [{ id: 7, name: "Apollo" }] as never;
const saved = (w: ReturnType<typeof mount>) => w.emitted("save")![0][0] as Record<string, unknown>;

describe("ContactForm", () => {
  it("spells the label Organization", () => {
    const w = mount(ContactForm, { props: { projects } });
    expect(w.text()).toContain("Organization");
    expect(w.text()).not.toContain("Organisation");
  });

  it("starts a personal person with one empty email row, which is not sent while blank", async () => {
    const w = mount(ContactForm, { props: { projects } });
    expect(w.findAll(".detail-row")).toHaveLength(1);
    await w.find("input[name=name]").setValue("  Ann ");
    await w.find("form").trigger("submit");
    expect(saved(w)).toEqual({ name: "Ann", kind: "person", organisation: "", job_title: "", notes: "", details: [], tags: [], projectId: null });
  });

  it("sends several details in order, with the input type fitting the kind", async () => {
    const w = mount(ContactForm, { props: { projects } });
    await w.find("input[name=name]").setValue("Ann");
    await w.find("[name=detail-value]").setValue(" ann@acme.example ");
    await w.find("input[name=detail-label]").setValue(" work ");
    await w.find(".detail-add").trigger("click");
    await w.findAll("select[name=detail-kind]")[1].setValue("address");
    await w.findAll("[name=detail-value]")[1].setValue("12 Harbour Road\nSpringfield");
    expect(w.findAll("[name=detail-value]")[1].element.tagName).toBe("TEXTAREA");
    expect(w.findAll("[name=detail-value]")[0].attributes("type")).toBe("email");
    await w.find("input[name=tags]").setValue("vip, , ai");
    await w.findAll("select[name=project] option")[1].setValue();
    await w.find("form").trigger("submit");
    expect(saved(w)).toMatchObject({
      details: [{ kind: "email", label: "work", value: "ann@acme.example" }, { kind: "address", label: "", value: "12 Harbour Road\nSpringfield" }],
      tags: ["vip", "ai"], projectId: 7,
    });
  });

  it("removes a row and keeps the others' values", async () => {
    const c = contact({ details: [{ kind: "phone", label: "a", value: "1" }, { kind: "phone", label: "b", value: "2" }] });
    const w = mount(ContactForm, { props: { contact: c, projects } });
    await w.find(".detail-remove").trigger("click");
    expect((w.find("[name=detail-value]").element as HTMLInputElement).value).toBe("2");
    await w.find("form").trigger("submit");
    expect(saved(w).details).toEqual([{ kind: "phone", label: "b", value: "2" }]);
  });

  it("allows at most twenty details", () => {
    const details = Array.from({ length: 20 }, (_, i) => ({ kind: "phone" as const, label: "", value: String(i) }));
    const w = mount(ContactForm, { props: { contact: contact({ details }), projects } });
    expect(w.find(".detail-add").attributes("disabled")).toBeDefined();
  });

  it("edits an existing contact: filled in, no project choice", () => {
    const w = mount(ContactForm, { props: { contact: contact({ organisation: "Acme", tags: ["a", "b"] }), projects } });
    expect((w.find("input[name=organisation]").element as HTMLInputElement).value).toBe("Acme");
    expect((w.find("input[name=tags]").element as HTMLInputElement).value).toBe("a, b");
    expect(w.find("select[name=project]").exists()).toBe(false);
    expect(w.findAll(".detail-row")).toHaveLength(0);
    expect(w.find("button[type=submit]").text()).toBe("Save");
  });

  it("does not send a blank name, and cancels", async () => {
    const w = mount(ContactForm, { props: { projects } });
    await w.find("form").trigger("submit");
    expect(w.emitted("save")).toBeUndefined();
    await w.find(".contact-cancel").trigger("click");
    expect(w.emitted("cancel")).toHaveLength(1);
  });
});
