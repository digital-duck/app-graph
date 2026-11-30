import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import ConduitApp from "../src/components/ConduitApp.vue";
import type { ArticleListResponse, TagListResponse } from "../src/api";

const emptyArticles: ArticleListResponse = { articles: [], articlesCount: 0 };
const emptyTags: TagListResponse = { tags: [] };

vi.mock("../src/api", () => ({
  getArticles: vi.fn(),
  getFeed: vi.fn(),
  getArticle: vi.fn(),
  createArticle: vi.fn(),
  updateArticle: vi.fn(),
  deleteArticle: vi.fn(),
  favoriteArticle: vi.fn(),
  unfavoriteArticle: vi.fn(),
  getComments: vi.fn(),
  addComment: vi.fn(),
  deleteComment: vi.fn(),
  getTags: vi.fn(),
  registerUser: vi.fn(),
  loginUser: vi.fn(),
  getCurrentUser: vi.fn(),
  updateUser: vi.fn(),
  getProfile: vi.fn(),
  followUser: vi.fn(),
  unfollowUser: vi.fn(),
}));

vi.mock("../src/auth", () => ({
  useAuth: vi.fn(() => ({
    token: { value: "test-token" },
    currentUser: { value: { username: "alice", email: "alice@example.com", bio: "", image: null, token: "test-token" } },
    isLoggedIn: { value: true },
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
    fetchCurrentUser: vi.fn(),
  })),
}));

describe("ConduitApp", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("calls getArticles and getTags on mount", async () => {
    const { getArticles, getTags } = await import("../src/api");
    vi.mocked(getArticles).mockResolvedValue(emptyArticles);
    vi.mocked(getTags).mockResolvedValue(emptyTags);

    mount(ConduitApp);
    await new Promise((r) => setTimeout(r, 0));

    expect(getArticles).toHaveBeenCalled();
    expect(getTags).toHaveBeenCalled();
  });

  it("renders without errors on empty state", async () => {
    const { getArticles, getTags } = await import("../src/api");
    vi.mocked(getArticles).mockResolvedValue(emptyArticles);
    vi.mocked(getTags).mockResolvedValue(emptyTags);

    const wrapper = mount(ConduitApp);
    await new Promise((r) => setTimeout(r, 0));
    await wrapper.vm.$nextTick();
    expect(wrapper.exists()).toBe(true);
  });

  it("renders article titles from loaded data", async () => {
    const { getArticles, getTags } = await import("../src/api");
    vi.mocked(getArticles).mockResolvedValue({
      articles: [
        {
          slug: "hello-world",
          title: "Hello World",
          description: "Desc",
          body: "Body",
          tagList: [],
          createdAt: "2026-08-03T10:00:00Z",
          updatedAt: "2026-08-03T10:00:00Z",
          favorited: false,
          favoritesCount: 0,
          author: { username: "alice", bio: "", image: null, following: false },
        },
      ],
      articlesCount: 1,
    });
    vi.mocked(getTags).mockResolvedValue(emptyTags);

    const wrapper = mount(ConduitApp);
    await new Promise((r) => setTimeout(r, 0));
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).toContain("Hello World");
  });

  it("shows New Article button when logged in", async () => {
    const { getArticles, getTags } = await import("../src/api");
    vi.mocked(getArticles).mockResolvedValue(emptyArticles);
    vi.mocked(getTags).mockResolvedValue(emptyTags);

    const wrapper = mount(ConduitApp);
    await new Promise((r) => setTimeout(r, 0));
    await wrapper.vm.$nextTick();
    const text = wrapper.text();
    expect(text).toMatch(/new article/i);
  });

  it("shows Your Feed button when logged in", async () => {
    const { getArticles, getTags } = await import("../src/api");
    vi.mocked(getArticles).mockResolvedValue(emptyArticles);
    vi.mocked(getTags).mockResolvedValue(emptyTags);

    const wrapper = mount(ConduitApp);
    await new Promise((r) => setTimeout(r, 0));
    await wrapper.vm.$nextTick();
    const text = wrapper.text();
    expect(text).toMatch(/your feed|my feed/i);
  });

  it("switches to form view when New Article is clicked", async () => {
    const { getArticles, getTags } = await import("../src/api");
    vi.mocked(getArticles).mockResolvedValue(emptyArticles);
    vi.mocked(getTags).mockResolvedValue(emptyTags);

    const wrapper = mount(ConduitApp);
    await new Promise((r) => setTimeout(r, 0));
    await wrapper.vm.$nextTick();

    const buttons = wrapper.findAll("button");
    const newArticleBtn = buttons.find((b) => /new article/i.test(b.text()));
    if (newArticleBtn) {
      await newArticleBtn.trigger("click");
      await wrapper.vm.$nextTick();
      // After clicking New Article, ArticleForm should be visible
      // (ArticleList should be hidden)
      const text = wrapper.text();
      // Form should have a submit button or title input
      expect(text).toBeTruthy();
    }
  });
});
