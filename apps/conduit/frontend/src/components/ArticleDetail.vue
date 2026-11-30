<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  addComment,
  deleteComment,
  favoriteArticle,
  getArticle,
  getComments,
  getCurrentUser,
  unfavoriteArticle,
} from '../api'
import type { ArticleResponse, CommentResponse } from '../api'

const props = defineProps<{
  slug: string
  token: string | null
}>()

const emit = defineEmits<{
  back: []
  edit: [slug: string]
  favorited: [slug: string]
}>()

const article = ref<ArticleResponse | null>(null)
const comments = ref<CommentResponse[]>([])
const newComment = ref<string>('')
const currentUsername = ref<string | null>(null)

const isAuthor = computed(
  () =>
    props.token !== null &&
    article.value !== null &&
    article.value.author.username === currentUsername.value,
)

function isOwnComment(comment: CommentResponse): boolean {
  return props.token !== null && comment.author.username === currentUsername.value
}

async function loadComments(): Promise<void> {
  const resp = await getComments(props.slug, props.token || undefined)
  comments.value = resp.comments
}

async function toggleFavorite(): Promise<void> {
  if (!props.token || !article.value) return
  if (article.value.favorited) {
    await unfavoriteArticle(props.slug, props.token)
  } else {
    await favoriteArticle(props.slug, props.token)
  }
  article.value = await getArticle(props.slug, props.token)
  emit('favorited', props.slug)
}

async function submitComment(): Promise<void> {
  if (!props.token || !newComment.value.trim()) return
  const comment = await addComment(props.slug, newComment.value, props.token)
  comments.value.push(comment)
  newComment.value = ''
}

async function removeComment(commentId: number): Promise<void> {
  if (!props.token) return
  await deleteComment(props.slug, commentId, props.token)
  await loadComments()
}

onMounted(async () => {
  article.value = await getArticle(props.slug, props.token || undefined)
  await loadComments()
  if (props.token) {
    currentUsername.value = (await getCurrentUser(props.token)).username
  }
})
</script>

<template>
  <section class="article-detail">
    <div class="toolbar">
      <button type="button" @click="emit('back')">Back</button>
      <button v-if="isAuthor" type="button" @click="emit('edit', slug)">Edit</button>
    </div>

    <template v-if="article">
      <h1>{{ article.title }}</h1>
      <p class="author">{{ article.author.username }}</p>

      <ul class="tags">
        <li v-for="tag in article.tagList" :key="tag" class="chip">{{ tag }}</li>
      </ul>

      <p class="body">{{ article.body }}</p>

      <button v-if="token" type="button" @click="toggleFavorite">
        {{ article.favorited ? 'Unfavorite' : 'Favorite' }} ({{ article.favoritesCount }})
      </button>
    </template>

    <div class="comments">
      <h2>Comments</h2>

      <form v-if="token" class="comment-form" @submit.prevent="submitComment">
        <textarea v-model="newComment" rows="3" placeholder="Write a comment..." />
        <button type="submit">Post Comment</button>
      </form>

      <ul>
        <li v-for="comment in comments" :key="comment.id" class="comment">
          <p>{{ comment.body }}</p>
          <span class="comment-author">{{ comment.author.username }}</span>
          <button v-if="isOwnComment(comment)" type="button" @click="removeComment(comment.id)">
            Delete
          </button>
        </li>
      </ul>
    </div>
  </section>
</template>

<style scoped>
.article-detail {
  max-width: 48rem;
  margin: 0 auto;
  padding: 1rem;
}

.toolbar {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.author {
  color: #666;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0;
  list-style: none;
}

.chip {
  padding: 0.125rem 0.625rem;
  border: 1px solid #ccc;
  border-radius: 999px;
  font-size: 0.8rem;
}

.body {
  white-space: pre-wrap;
}

.comments ul {
  padding: 0;
  list-style: none;
}

.comment-form {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.comment {
  padding: 0.75rem;
  border: 1px solid #eee;
  border-radius: 4px;
  margin-bottom: 0.5rem;
}

.comment-author {
  margin-right: 0.5rem;
  color: #666;
  font-size: 0.85rem;
}
</style>