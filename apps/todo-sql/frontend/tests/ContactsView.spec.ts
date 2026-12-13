// Node verification: contacts_view
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/contactsApi";
import { ApiError } from "../src/http";
import * as projects from "../src/projectsApi";
import ContactsView from "../src/views/ContactsView.vue";
import { contact } from "./factory";

vi.mock("../src/contactsApi", async (original) => ({
  ...(await original<object>()), listContacts: vi.fn(), listContactTags: vi.fn(), createContact: vi.fn(), updateContact: vi.fn(), deleteContact: vi.fn(),
}));
vi.mock("../src/projectsApi", async (original) => ({ ...(await original<object>()), listProjects: vi.fn() }));

const project = (id: number, name: string, role: string) => ({ id, name, description: "", status: "active", start_date: null, due_date: null, role, task_count: 0, open_task_count: 0 });

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listContacts).mockResolvedValue({ total: 2, items: [contact({ id: 1, name: "Ann" }), contact({ id: 2, name: "Bob", can_edit: false })] });
  vi.mocked(api.listContactTags).mockResolvedValue(["vip"]);
  vi.mocked(api.createContact).mockResolvedValue(contact());
  vi.mocked(api.updateContact).mockResolvedValue(contact());
  vi.mocked(api.deleteContact).mockResolvedValue(undefined);
  vi.mocked(projects.listProjects).mockResolvedValue([project(7, "Apollo", "owner"), project(8, "Gemini", "viewer")] as never);
});

async function mounted() {
  const w = mount(ContactsView, { global: { stubs: { RouterLink: RouterLinkStub } } });
  await flushPromises();
  return w;
}

describe("ContactsView", () => {
  it("the search form has the words box, the Search button below it, and the filters below the button", async () => {
    const w = await mounted();
    const form = w.find("form.search-form");
    const kids = form.element.children;
    expect(Array.from(kids).map((k) => k.className.split(" ")[0])).toEqual(["search-row", "button-primary", "filter-row"]);
    const row = form.find(".search-row");
    expect(row.find("label.search-words input[name=q]").exists()).toBe(true);
    expect(row.find("input[name=organisation]").exists()).toBe(true);
    expect(row.find("label.search-organization").text()).toContain("Organization");
    expect(form.element.parentElement!.className).toContain("panel");
    const button = form.find("button[type=submit]");
    expect(kids[1]).toBe(button.element);
    expect(button.classes()).toEqual(expect.arrayContaining(["button-primary", "search-button"]));
    expect(button.find("span.btn-icon").text()).toBe("🔍");
    expect(button.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(button.find("span.btn-label").text()).toBe("Search");
    const filters = form.find(".filter-row");
    expect(filters.find("button").exists()).toBe(false);
    expect(filters.find("select[name=kind]").exists()).toBe(true);
    expect(filters.find("select[name=scope]").exists()).toBe(true);
    expect(form.find(".filter-row input[name=organisation]").exists()).toBe(false);
  });

  it("the add button starts with a + and the search button with a magnifier, both decorative, with their plain names kept", async () => {
    const w = await mounted();
    const add = w.find("button.contact-new");
    expect(add.find("span.btn-icon").text()).toBe("+");
    expect(add.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(add.find("span.btn-label").text()).toBe("New contact");
    const search = w.find("form button[type=submit].button-primary");
    expect(search.find("span.btn-icon").text()).toBe("🔍");
    expect(search.find("span.btn-icon").attributes("aria-hidden")).toBe("true");
    expect(search.find("span.btn-label").text()).toBe("Search");
  });

  it("lists contacts with a count", async () => {
    const w = await mounted();
    expect(w.findAll(".contact-name").map((n) => n.text())).toEqual(["Ann", "Bob"]);
    expect(w.find(".contact-count").text()).toBe("1–2 of 2");
    expect(api.listContacts).toHaveBeenCalledWith({ q: "", kind: "", tag: "", organisation: "", personal: false, projectId: null, limit: 20, offset: 0 });
  });

  it("says so when there are none, and when loading fails", async () => {
    vi.mocked(api.listContacts).mockResolvedValue({ total: 0, items: [] });
    expect((await mounted()).find(".empty").text()).toBe("No contacts found.");
    vi.mocked(api.listContacts).mockRejectedValue(new Error("x"));
    expect((await mounted()).find("[role=alert]").text()).toBe("Could not load contacts. Is the backend running?");
  });

  it("filters by words, kind, organisation, place and tag", async () => {
    const w = await mounted();
    await w.find("input[name=q]").setValue("ann");
    await w.find("select[name=kind]").setValue("organisation");
    await w.find(".search-form input[name=organisation]").setValue("Acme");
    await w.find("select[name=tag]").setValue("vip");
    await w.findAll("select[name=scope] option")[2].setValue();
    await w.find(".search-form").trigger("submit");
    await flushPromises();
    expect(api.listContacts).toHaveBeenLastCalledWith({ q: "ann", kind: "organisation", tag: "vip", organisation: "Acme", personal: false, projectId: 7, limit: 20, offset: 0 });
  });

  it("pages", async () => {
    vi.mocked(api.listContacts).mockResolvedValue({ total: 45, items: [contact()] });
    const w = await mounted();
    await w.find(".contact-next").trigger("click");
    await flushPromises();
    expect(api.listContacts).toHaveBeenLastCalledWith(expect.objectContaining({ offset: 20 }));
  });

  it("adds a contact, offering only projects where the user can write", async () => {
    const w = await mounted();
    await w.find(".contact-new").trigger("click");
    expect(w.findAll(".contact-editor select[name=project] option").map((o) => o.text())).toEqual(["Personal (only me)", "Apollo"]);
    await w.find(".contact-editor input[name=name]").setValue("Cy");
    await w.find(".contact-editor form").trigger("submit");
    await flushPromises();
    expect(api.createContact).toHaveBeenCalledWith(expect.objectContaining({ name: "Cy", projectId: null }));
    expect(w.find(".contact-editor").exists()).toBe(false);
  });

  it("edits and deletes", async () => {
    const w = await mounted();
    await w.find(".contact-edit").trigger("click");
    await w.find(".contact-editor input[name=name]").setValue("Anna");
    await w.find(".contact-editor form").trigger("submit");
    await flushPromises();
    expect(api.updateContact).toHaveBeenCalledWith(1, expect.objectContaining({ name: "Anna" }));
    await w.find(".contact-delete").trigger("click");
    await flushPromises();
    expect(api.deleteContact).toHaveBeenCalledWith(1);
  });

  it.each([[new ApiError(422, "x"), "Could not save the contact. Check the emails, phone numbers and web addresses."], [new Error("x"), "Could not save the contact."]])(
    "explains a failed save and keeps the form open", async (failure, message) => {
      vi.mocked(api.createContact).mockRejectedValue(failure);
      const w = await mounted();
      await w.find(".contact-new").trigger("click");
      await w.find(".contact-editor input[name=name]").setValue("Cy");
      await w.find(".contact-editor form").trigger("submit");
      await flushPromises();
      expect(w.find("[role=alert]").text()).toBe(message);
      expect(w.find(".contact-editor").exists()).toBe(true);
    });
});
