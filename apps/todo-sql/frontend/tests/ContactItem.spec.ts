// Node verification: contact_item
import { mount, RouterLinkStub } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import ContactItem from "../src/components/ContactItem.vue";
import { contact } from "./factory";

const mounted = (over = {}) => mount(ContactItem, { props: { contact: contact(over) }, global: { stubs: { RouterLink: RouterLinkStub } } });

describe("ContactItem", () => {
  it("spells the badge of an organization with a z", () => {
    const w = mount(ContactItem, { props: { contact: contact({ kind: "organisation" }) }, global: { stubs: { RouterLink: RouterLinkStub } } });
    expect(w.find(".contact-kind").text()).toBe("Organization");
  });

  it("shows name, role and scope", () => {
    const w = mounted({ job_title: "Engineer", organisation: "Acme", notes: "met", tags: ["vip"] });
    expect(w.find(".contact-name").text()).toBe("Ann Lee");
    expect(w.find(".contact-role").text()).toBe("Engineer · Acme");
    expect(w.find(".contact-scope").text()).toBe("Personal");
    expect(w.find(".contact-notes").text()).toBe("met");
    expect(w.findAll(".tag").map((t) => t.text())).toEqual(["vip"]);
    expect(w.find(".contact-kind").exists()).toBe(false);
    expect(mounted({ kind: "organisation", project_name: "Apollo" }).find(".contact-scope").text()).toBe("Apollo");
  });

  it("groups details by kind, keeping each kind's order, with safe links", () => {
    const w = mounted({ details: [
      { kind: "url", label: "", value: "https://a.example" }, { kind: "email", label: "work", value: "a@acme.example" },
      { kind: "address", label: "", value: "12 Road" }, { kind: "email", label: "", value: "b@home.example" }, { kind: "phone", label: "", value: "+1 2" },
    ] });
    expect(w.findAll(".contact-detail dd").map((d) => d.text())).toEqual(["a@acme.example", "b@home.example", "+1 2", "12 Road", "https://a.example"]);
    expect(w.findAll(".contact-detail dt")[0].text()).toBe("Email (work)");
    expect(w.findAll(".contact-detail a").map((a) => a.attributes("href"))).toEqual(["mailto:a@acme.example", "mailto:b@home.example", "tel:+12", "https://a.example"]);
    expect(w.findAll(".contact-detail a")[3].attributes("target")).toBe("_blank");
    expect(w.find(".detail-text").text()).toBe("12 Road");
  });

  it("lists the linked tasks and notes", () => {
    const w = mounted({ tasks: [{ id: 1, project_id: 7, title: "fix" }], linked_notes: [{ id: 2, title: "a book" }] });
    expect(w.findComponent(RouterLinkStub).props("to")).toEqual({ name: "project", params: { id: 7 } });
    expect(w.find(".contact-task").text()).toBe("fix");
    expect(w.find(".contact-note").text()).toBe("a book");
  });

  it("offers edit and delete only to those who may change it", async () => {
    const w = mounted();
    await w.find(".contact-edit").trigger("click");
    await w.find(".contact-delete").trigger("click");
    expect(w.emitted("edit")).toHaveLength(1);
    expect(w.emitted("remove")).toHaveLength(1);
    expect(mounted({ can_edit: false }).find(".actions").exists()).toBe(false);
  });
});
