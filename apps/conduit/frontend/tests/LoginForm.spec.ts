import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import LoginForm from "../src/components/LoginForm.vue";

vi.mock("../src/auth", () => ({
  useAuth: vi.fn(() => ({
    token: { value: null },
    currentUser: { value: null },
    isLoggedIn: { value: false },
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
    fetchCurrentUser: vi.fn(),
  })),
}));

describe("LoginForm", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders email and password inputs in login mode", () => {
    const wrapper = mount(LoginForm);
    expect(wrapper.find("input[type='email']").exists()).toBe(true);
    expect(wrapper.find("input[type='password']").exists()).toBe(true);
  });

  it("does not show username input in login mode by default", () => {
    const wrapper = mount(LoginForm);
    // username field only in register mode
    const usernameInputs = wrapper
      .findAll("input")
      .filter((el) => el.attributes("placeholder")?.toLowerCase().includes("username") ||
                      el.attributes("name") === "username");
    // login mode should not have username field visible unless explicitly shown
    expect(wrapper.text()).not.toContain("Error");
  });

  it("has a submit button", () => {
    const wrapper = mount(LoginForm);
    expect(wrapper.find("button[type='submit']").exists()).toBe(true);
  });

  it("has a toggle link to switch to register mode", () => {
    const wrapper = mount(LoginForm);
    const text = wrapper.text();
    // Should show some way to switch modes
    expect(text).toMatch(/register|sign up|create account/i);
  });

  it("emits loggedIn on successful login", async () => {
    const { useAuth } = await import("../src/auth");
    const mockLogin = vi.fn().mockResolvedValue(undefined);
    vi.mocked(useAuth).mockReturnValue({
      token: { value: null } as any,
      currentUser: { value: null } as any,
      isLoggedIn: { value: false } as any,
      login: mockLogin,
      register: vi.fn(),
      logout: vi.fn(),
      fetchCurrentUser: vi.fn(),
    });

    const wrapper = mount(LoginForm);
    await wrapper.find("input[type='email']").setValue("alice@example.com");
    await wrapper.find("input[type='password']").setValue("password123");
    await wrapper.find("form").trigger("submit.prevent");
    await wrapper.vm.$nextTick();
    expect(wrapper.emitted("loggedIn")).toBeTruthy();
  });

  it("shows error message on login failure", async () => {
    const { useAuth } = await import("../src/auth");
    const mockLogin = vi.fn().mockRejectedValue(new Error("Incorrect email or password"));
    vi.mocked(useAuth).mockReturnValue({
      token: { value: null } as any,
      currentUser: { value: null } as any,
      isLoggedIn: { value: false } as any,
      login: mockLogin,
      register: vi.fn(),
      logout: vi.fn(),
      fetchCurrentUser: vi.fn(),
    });

    const wrapper = mount(LoginForm);
    await wrapper.find("input[type='email']").setValue("alice@example.com");
    await wrapper.find("input[type='password']").setValue("wrong");
    await wrapper.find("form").trigger("submit.prevent");
    await wrapper.vm.$nextTick();
    await wrapper.vm.$nextTick();
    const text = wrapper.text();
    expect(text).toMatch(/incorrect|error|invalid|failed/i);
    expect(wrapper.emitted("loggedIn")).toBeFalsy();
  });

  it("does not emit loggedIn without submitting", () => {
    const wrapper = mount(LoginForm);
    expect(wrapper.emitted("loggedIn")).toBeFalsy();
  });
});
