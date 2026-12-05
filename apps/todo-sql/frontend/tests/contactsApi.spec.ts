// Node verification: contact_api
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../src/contactsApi";

const BASE = "http://localhost:8000";
const fetchMock = vi.fn();
const call = () => fetchMock.mock.calls.at(-1) as [string, RequestInit | undefined];

beforeEach(() => {
  fetchMock.mockResolvedValue({ ok: true, status: 200, text: async () => "{}" });
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => { fetchMock.mockReset(); vi.unstubAllGlobals(); });

const input: api.ContactInput = { name: "Ann", kind: "person", organisation: "Acme", job_title: "", notes: "", details: [{ kind: "email", label: "", value: "a@b.co" }], tags: ["x"], projectId: 3 };

describe("contactsApi", () => {
  it("names the kinds of contact and of detail", () => {
    expect(api.CONTACT_KINDS).toEqual(["person", "organisation"]);
    expect(api.DETAIL_KINDS).toEqual(["email", "phone", "address", "url"]);
    expect(api.DETAIL_NAMES.url).toBe("Web address");
  });

  it("lists with no parameters as exactly /contacts", async () => {
    await api.listContacts();
    expect(call()[0]).toBe(`${BASE}/contacts`);
  });

  it("sends only the filters that are set, personal replacing the project", async () => {
    await api.listContacts({ q: " ann ", kind: "person", tag: "vip", organisation: " Acme ", projectId: 4, limit: 20, offset: 40 });
    expect(call()[0]).toBe(`${BASE}/contacts?q=ann&kind=person&tag=vip&organisation=Acme&project_id=4&limit=20&offset=40`);
    await api.listContacts({ q: " ", kind: "", organisation: "", personal: true, projectId: 4, offset: 0 });
    expect(call()[0]).toBe(`${BASE}/contacts?personal=true`);
  });

  it("creates with the project, updates without it, deletes and lists tags", async () => {
    await api.createContact(input);
    expect(call()[1]?.method).toBe("POST");
    expect(JSON.parse(call()[1]?.body as string)).toMatchObject({ name: "Ann", project_id: 3, details: input.details });
    await api.updateContact(9, input);
    expect(call()[0]).toBe(`${BASE}/contacts/9`);
    expect(call()[1]?.method).toBe("PATCH");
    expect(Object.keys(JSON.parse(call()[1]?.body as string))).not.toContain("project_id");
    await api.listContactTags();
    expect(call()[0]).toBe(`${BASE}/contacts/tags`);
    fetchMock.mockResolvedValue({ ok: true, status: 204, text: async () => "" });
    await api.deleteContact(9);
    expect(call()[1]?.method).toBe("DELETE");
  });

  it.each([
    ["url", "https://a.example/x", "https://a.example/x"], ["url", "javascript:alert(1)", null],
    ["email", "ann@acme.example", "mailto:ann@acme.example"], ["email", "a?subject=x@b.co", "mailto:a%3Fsubject%3Dx@b.co"],
    ["phone", "+1 (555) 010-7788", "tel:+15550107788"], ["address", "12 Harbour Road", null],
  ])("links a %s %s", (kind, value, link) => {
    expect(api.detailLink({ kind: kind as api.DetailKind, label: "", value })).toBe(link);
  });
});
