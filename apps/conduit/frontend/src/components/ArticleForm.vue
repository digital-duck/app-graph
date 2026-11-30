<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { createArticle, updateArticle } from '../api'
import type { ArticleResponse } from '../api'

const props = defineProps<{
  article: ArticleResponse | null
  token: string
}>()

const emit = defineEmits<{
  saved: [slug: string]
  cancelled: []
}>()

const title = ref<string>('')
const description = ref<string>('')
const body = ref<string>('')
const tagInput = ref<string>('')
const tags = ref<string[]>([])
const error = ref<string>('')

onMounted(() => {
  if (props.article !== null) {
    title.value = props.article.title
    description.value = props.article.description
    body.value = props.article.body
    tags.value = [...props.article.tagList]
  }
})

function addTag(): void {
  const trimmed = tagInput.value.trim()
  if (trimmed) {
    tags.value.push(trimmed)
    tagInput.value = ''
  }
}

function removeTag(index: number): void {
  tags.value.splice(index, 1)
}

async function submit(): Promise<void> {
  if (!title.value.trim()) {
    error.value = 'Title is required'
    return
  }
  error.value = ''
  try {
    let result: ArticleResponse
    if (props.article === null) {
      result = await createArticle(
        {
          title: title.value,
          description: description.value,
          body: body.value,
          tagList: tags.value,
        },
        props.token,
      )
    } else {
      result = await updateArticle(
        props.article.slug,
        { title: title.value, description: description.value, body: body.value },
        props.token,
      )
    }
    emit('saved', result.slug)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to save article'
  }
}
</script>

<template>
  <form class="article-form" @submit.prevent="submit">
    <p v-if="error" class="error">{{ error }}</p>

    <input v-model="title" type="text" placeholder="Article Title" />
    <input v-model="description" type="text" placeholder="What's this article about?" />
    <textarea v-model="body" rows="8" placeholder="Write your article"></textarea>

    <div class="tag-entry">
      <input
        v-model="tagInput"
        type="text"
        placeholder="Enter tags"
        @keydown.enter.prevent="addTag"
      />
      <button type="button" @click="addTag">Add tag</button>
    </div>

    <ul class="tag-list">
      <li v-for="(tag, index) in tags" :key="`${tag}-${index}`" class="tag-chip">
        {{ tag }}
        <button type="button" aria-label="Remove tag" @click="removeTag(index)">×</button>
      </li>
    </ul>

    <div class="actions">
      <button type="button" @click="emit('cancelled')">Cancel</button>
      <button type="submit">Publish</button>
    </div>
  </form>
</template>

<style scoped>
.article-form {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.error {
  color: #b91c1c;
  margin: 0;
}

input,
textarea {
  padding: 0.5rem 0.75rem;
  border: 1px solid #ccc;
  border-radius: 4px;
  font: inherit;
}

.tag-entry {
  display: flex;
  gap: 0.5rem;
}

.tag-entry input {
  flex: 1;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  list-style: none;
  padding: 0;
  margin: 0;
}

.tag-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.125rem 0.5rem;
  background: #e5e7eb;
  border-radius: 999px;
  font-size: 0.875rem;
}

.tag-chip button {
  border: none;
  background: none;
  cursor: pointer;
  padding: 0;
  line-height: 1;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
}
</style>