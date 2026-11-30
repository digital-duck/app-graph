<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import {
  favoriteArticle,
  getArticle,
  getArticles,
  getFeed,
  getTags,
  unfavoriteArticle,
} from '../api'
import type { ArticleResponse } from '../api'
import { useAuth } from '../auth'
import ArticleList from './ArticleList.vue'
import TagSidebar from './TagSidebar.vue'
import ArticleDetail from './ArticleDetail.vue'
import ArticleForm from './ArticleForm.vue'

const auth = useAuth()

const pageSize = 20

const articles = ref<ArticleResponse[]>([])
const articlesCount = ref<number>(0)
const allTags = ref<string[]>([])
const selectedTag = ref<string>('')
const currentPage = ref<number>(1)
const feedMode = ref<'global' | 'feed'>('global')
const view = ref<'list' | 'detail' | 'form'>('list')
const activeSlug = ref<string | null>(null)
const editArticle = ref<ArticleResponse | null>(null)

async function loadData(): Promise<void> {
  const offset = (currentPage.value - 1) * pageSize
  const token = auth.token.value || undefined
  const resp =
    feedMode.value === 'feed' && token
      ? await getFeed(token, { limit: pageSize, offset })
      : await getArticles(
          {
            limit: pageSize,
            offset,
            ...(selectedTag.value ? { tag: selectedTag.value } : {}),
          },
          token,
        )
  articles.value = resp.articles
  articlesCount.value = resp.articlesCount
  const tagResp = await getTags()
  allTags.value = tagResp.tags
}

function handleClickArticle(slug: string): void {
  activeSlug.value = slug
  view.value = 'detail'
}

async function handleFavoriteArticle(slug: string): Promise<void> {
  const token = auth.token.value
  if (!token) return
  const article = articles.value.find((a) => a.slug === slug)
  if (!article) return
  if (article.favorited) {
    await unfavoriteArticle(slug, token)
  } else {
    await favoriteArticle(slug, token)
  }
  await loadData()
}

function handleNewArticle(): void {
  editArticle.value = null
  view.value = 'form'
}

async function handleEditArticle(slug: string): Promise<void> {
  editArticle.value =
    articles.value.find((a) => a.slug === slug) ||
    (await getArticle(slug, auth.token.value || undefined))
  view.value = 'form'
}

async function handleSaved(slug: string): Promise<void> {
  view.value = 'detail'
  activeSlug.value = slug
  await loadData()
}

function handleBack(): void {
  view.value = 'list'
  activeSlug.value = null
}

function handleTagSelect(tag: string): void {
  selectedTag.value = tag
  currentPage.value = 1
  feedMode.value = 'global'
}

function handleFeedModeSwitch(mode: 'global' | 'feed'): void {
  feedMode.value = mode
  selectedTag.value = ''
  currentPage.value = 1
}

function handleChangePage(page: number): void {
  currentPage.value = page
}

async function logout(): Promise<void> {
  await auth.logout()
  view.value = 'list'
}

watch([selectedTag, currentPage, feedMode], loadData)

onMounted(async () => {
  await loadData()
})
</script>

<template>
  <nav>
    <button type="button" @click="handleFeedModeSwitch('global')">Global Feed</button>
    <button v-if="auth.isLoggedIn.value" type="button" @click="handleFeedModeSwitch('feed')">
      Your Feed
    </button>
    <button v-if="auth.isLoggedIn.value" type="button" @click="handleNewArticle">
      New Article
    </button>
    <button v-if="auth.isLoggedIn.value" type="button" @click="logout">Logout</button>
  </nav>

  <div class="layout">
    <div v-if="view === 'list'" class="list-view">
      <ArticleList
        :articles="articles"
        :articlesCount="articlesCount"
        :currentPage="currentPage"
        :pageSize="pageSize"
        @clickArticle="handleClickArticle"
        @favoriteArticle="handleFavoriteArticle"
        @changePage="handleChangePage"
      />
      <TagSidebar
        :tags="allTags"
        :selectedTag="selectedTag"
        @selectTag="handleTagSelect"
      />
    </div>

    <ArticleDetail
      v-if="view === 'detail' && activeSlug"
      :slug="activeSlug"
      :token="auth.token.value"
      @back="handleBack"
      @edit="handleEditArticle"
      @favorited="loadData"
    />

    <ArticleForm
      v-if="view === 'form' && auth.token.value"
      :article="editArticle"
      :token="auth.token.value"
      @saved="handleSaved"
      @cancelled="handleBack"
    />
  </div>
</template>

<style scoped>
nav {
  display: flex;
  gap: 0.5rem;
  padding: 0.75rem 1rem;
  border-bottom: 1px solid #eee;
}

nav button {
  padding: 0.35rem 0.75rem;
  border: 1px solid #ccc;
  border-radius: 4px;
  background: #fff;
  cursor: pointer;
}

.layout {
  max-width: 64rem;
  margin: 0 auto;
  padding: 1rem;
}

.list-view {
  display: grid;
  grid-template-columns: 1fr 14rem;
  gap: 1.5rem;
  align-items: start;
}
</style>