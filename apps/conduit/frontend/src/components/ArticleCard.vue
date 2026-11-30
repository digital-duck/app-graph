<script setup lang="ts">
import type { ArticleResponse } from '../api'

defineProps<{
  article: ArticleResponse
}>()

defineEmits<{
  click: [slug: string]
  favorite: [slug: string]
}>()

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString()
}
</script>

<template>
  <div class="article-card">
    <div class="article-meta">
      <span class="author">{{ article.author.username }}</span>
      <span class="date">{{ formatDate(article.createdAt) }}</span>
      <button class="favorite-btn" @click.stop="$emit('favorite', article.slug)">
        ♥ {{ article.favoritesCount }}
      </button>
    </div>
    <h2 class="title" @click="$emit('click', article.slug)">{{ article.title }}</h2>
    <p class="description">{{ article.description }}</p>
    <div class="tags">
      <span v-for="tag in article.tagList" :key="tag" class="tag">{{ tag }}</span>
    </div>
    <button class="read-more" @click="$emit('click', article.slug)">Read more...</button>
  </div>
</template>

<style scoped>
.article-card {
  border: 1px solid #e0e0e0;
  border-radius: 4px;
  padding: 1rem;
}

.article-meta {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
}

.title {
  cursor: pointer;
  margin: 0.5rem 0;
}

.title:hover {
  text-decoration: underline;
}

.description {
  color: #555;
  margin: 0.5rem 0;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem;
  margin: 0.5rem 0;
}

.tag {
  background: #f0f0f0;
  border-radius: 2px;
  padding: 0.1rem 0.4rem;
  font-size: 0.8rem;
}

.favorite-btn,
.read-more {
  cursor: pointer;
}
</style>