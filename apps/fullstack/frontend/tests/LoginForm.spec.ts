import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import LoginForm from "../src/components/LoginForm.vue";

// Mock the auth module — vi.fn() required so tests can call .mockReturnValue()
vi.mock("../src/auth", () => ({
  useAuth: vi.fn(() => ({
    isLoggedIn: { value: false },
    login: vi.fn(),
    logout: vi.fn(),
    fetchCurrentUser: vi.fn(),
    currentUser: { value: null },
    token: { value: null },
  })),
}));

describe("LoginForm", () => {
  it("renders email and password inputs", () => {
    const wrapper = mount(LoginForm);
    expect(wrapper.find("input[type='email']").exists()).toBe(true);
    expect(wrapper.find("input[type='password']").exists()).toBe(true);
  });

  it("renders a submit button", () => {
    const wrapper = mount(LoginForm);
    expect(wrapper.find("button[type='submit']").exists()).toBe(true);
  });

  it("emits loggedIn on successful login", async () => {
    const { useAuth } = await import("../src/auth");
    const mockLogin = vi.fn().mockResolvedValue(undefined);
    vi.mocked(useAuth).mockReturnValue({
      isLoggedIn: { value: false } as any,
      login: mockLogin,
      logout: vi.fn(),
      fetchCurrentUser: vi.fn(),
      currentUser: { value: null } as any,
      token: { value: null } as any,
    });

    const wrapper = mount(LoginForm);
    await wrapper.find("input[type='email']").setValue("a@b.com");
    await wrapper.find("input[type='password']").setValue("password123");
    await wrapper.find("form").trigger("submit.prevent");
    await wrapper.vm.$nextTick();
    expect(wrapper.emitted("loggedIn")).toBeTruthy();
  });

  it("shows error message on login failure", async () => {
    const { useAuth } = await import("../src/auth");
    const mockLogin = vi.fn().mockRejectedValue(new Error("Invalid credentials"));
    vi.mocked(useAuth).mockReturnValue({
      isLoggedIn: { value: false } as any,
      login: mockLogin,
      logout: vi.fn(),
      fetchCurrentUser: vi.fn(),
      currentUser: { value: null } as any,
      token: { value: null } as any,
    });

    const wrapper = mount(LoginForm);
    await wrapper.find("input[type='email']").setValue("a@b.com");
    await wrapper.find("input[type='password']").setValue("wrong");
    await wrapper.find("form").trigger("submit.prevent");
    await wrapper.vm.$nextTick();
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).toContain("Invalid");
    expect(wrapper.emitted("loggedIn")).toBeFalsy();
  });

  it("does not emit loggedIn without submitting", () => {
    const wrapper = mount(LoginForm);
    expect(wrapper.emitted("loggedIn")).toBeFalsy();
  });
});
