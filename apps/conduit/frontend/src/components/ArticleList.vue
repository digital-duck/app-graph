<script setup lang="ts">
import { computed } from 'vue'
import type { ArticleResponse } from '../api'
import ArticleCard from './ArticleCard.vue'

const props = withDefaults(defineProps<{
  articles: ArticleResponse[]
  articlesCount: number
  currentPage: number
  pageSize?: number
}>(), {
  pageSize: 20
})

defineEmits<{
  clickArticle: [slug: string]
  favoriteArticle: [slug: string]
  changePage: [page: number]
}>()

const totalPages = computed(() => Math.ceil(props.articlesCount / props.pageSize))
</script>

<template>
  <div class="article-list">
    <div v-if="articles.length === 0" class="empty-state">No articles here... yet.</div>
    <ArticleCard
      v-for="article in articles"
      :key="article.slug"
      :article="article"
      @click="$emit('clickArticle', $event)"
      @favorite="$emit('favoriteArticle', $event)"
    />
    <div v-if="articlesCount > pageSize" class="pagination">
      <button
        v-for="p in totalPages"
        :key="p"
        :class="{ active: p === currentPage }"
        @click="$emit('changePage', p)"
      >{{ p }}</button>
    </div>
  </div>
</template>

<style scoped>
.article-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.empty-state {
  color: #999;
  padding: 2rem 0;
  text-align: center;
}

.pagination {
  display: flex;
  gap: 0.25rem;
  flex-wrap: wrap;
  margin-top: 1rem;
}

.pagination button {
  padding: 0.25rem 0.6rem;
  cursor: pointer;
  border: 1px solid #ccc;
  background: #fff;
  border-radius: 3px;
}

.pagination button.active {
  background: #5cb85c;
  color: #fff;
  border-color: #5cb85c;
}
</style>