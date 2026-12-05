// Node verification: contact_links
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/linksApi";
import ContactLinks from "../src/components/ContactLinks.vue";

vi.mock("../src/linksApi", async (original) => ({ ...(await original<object>()), listLinks: vi.fn(), addLink: vi.fn(), removeLink: vi.fn() }));

const ref = (id: number, name: string, over = {}) => ({ id, name, kind: "person" as const, organisation: "", email: null, phone: null, ...over });
const ann = ref(1, "Ann", { organisation: "Acme", email: "ann@acme.example", phone: "+1 555" });

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listLinks).mockResolvedValue({ can_link: true, items: [ann], candidates: [ref(2, "Bob", { organisation: "Zed" })] });
  vi.mocked(api.addLink).mockResolvedValue({ can_link: true, items: [ann, ref(2, "Bob")], candidates: [] });
  vi.mocked(api.removeLink).mockResolvedValue(undefined);
});

async function mounted(path = "/notes/9/contacts") {
  const w = mount(ContactLinks, { props: { path } });
  await flushPromises();
  return w;
}
const names = (w: Awaited<ReturnType<typeof mounted>>) => w.findAll(".linked-contact .contact-name").map((c) => c.text());

describe("ContactLinks", () => {
  it("shows the linked contacts with ways to reach them", async () => {
    const w = await mounted();
    expect(names(w)).toEqual(["Ann"]);
    expect(w.find(".linked-organisation").text()).toBe("Acme");
    expect(w.find("a.linked-email").attributes("href")).toBe("mailto:ann@acme.example");
    expect(w.find("a.linked-phone").attributes("href")).toBe("tel:+1555");
  });

  it("links a candidate", async () => {
    const w = await mounted();
    expect(w.find(".link-add").attributes("disabled")).toBeDefined();
    expect(w.findAll("select option")[1].text()).toBe("Bob (Zed)");
    await w.findAll("select[name=contact] option")[1].setValue();
    await w.find(".link-add").trigger("click");
    await flushPromises();
    expect(api.addLink).toHaveBeenCalledWith("/notes/9/contacts", 2);
    expect(names(w)).toEqual(["Ann", "Bob"]);
    expect(w.find("select").exists()).toBe(false);
    expect(w.emitted("changed")).toHaveLength(1);
  });

  it("unlinks and reloads", async () => {
    const w = await mounted();
    await w.find(".link-remove").trigger("click");
    await flushPromises();
    expect(api.removeLink).toHaveBeenCalledWith("/notes/9/contacts", 1);
    expect(api.listLinks).toHaveBeenCalledTimes(2);
    expect(w.emitted("changed")).toHaveLength(1);
  });

  it("offers nothing to someone who may not link", async () => {
    vi.mocked(api.listLinks).mockResolvedValue({ can_link: false, items: [], candidates: [] });
    const w = await mounted();
    expect(w.find(".link-empty").text()).toBe("No contacts linked.");
    expect(w.find("select").exists() || w.find("button").exists()).toBe(false);
  });

  it("explains failures and follows its address", async () => {
    vi.mocked(api.listLinks).mockRejectedValueOnce(new Error("x"));
    const w = await mounted();
    expect(w.find("[role=alert]").text()).toBe("Could not load the contacts.");
    await w.setProps({ path: "/notes/10/contacts" });
    await flushPromises();
    expect(w.find("[role=alert]").exists()).toBe(false);
    vi.mocked(api.addLink).mockRejectedValue(new Error("x"));
    await w.findAll("select[name=contact] option")[1].setValue();
    await w.find(".link-add").trigger("click");
    await flushPromises();
    expect(w.find("[role=alert]").text()).toBe("Could not link the contact.");
    expect(w.emitted("changed")).toBeUndefined();
  });
});
