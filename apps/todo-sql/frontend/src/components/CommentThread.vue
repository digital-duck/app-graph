<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { addComment, deleteComment, listComments } from '../commentsApi'
import type { Comment } from '../commentsApi'
import { localTime } from '../dates'

const props = defineProps<{
  // the thread's address: taskComments(...) or noteComments(...)
  path: string
}>()

const emit = defineEmits<{
  changed: []
}>()

const comments = ref<Comment[]>([])
const canWrite = ref<boolean>(false)
const draft = ref<string>('')
const loading = ref<boolean>(true)
const sending = ref<boolean>(false)
const error = ref<string>('')

async function load() {
  const path = props.path
  try {
    const list = await listComments(path)
    if (path !== props.path) return
    comments.value = list.items
    canWrite.value = list.can_write
    error.value = ''
  } catch {
    if (path !== props.path) return
    error.value = 'Could not load the comments.'
  }
  loading.value = false
}

onMounted(load)
watch(
  () => props.path,
  () => {
    comments.value = []
    canWrite.value = false
    draft.value = ''
    loading.value = true
    void load()
  },
)

async function onAdd() {
  const body = draft.value.trim()
  if (!body || sending.value) return
  sending.value = true
  try {
    comments.value.push(await addComment(props.path, body))
    draft.value = ''
    error.value = ''
    emit('changed')
  } catch {
    error.value = 'Could not add the comment.'
  }
  sending.value = false
}

async function onDelete(id: number) {
  try {
    await deleteComment(props.path, id)
    comments.value = comments.value.filter((c) => c.id !== id)
    error.value = ''
    emit('changed')
  } catch {
    error.value = 'Could not delete the comment.'
  }
}
</script>

<template>
  <section class="comments">
    <h3 class="editor-heading">Comments</h3>
    <p v-if="error" class="page-error comment-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <p v-else-if="comments.length === 0" class="muted comment-empty">No comments yet.</p>
    <ul v-else class="comment-list">
      <li v-for="c in comments" :key="c.id" class="comment">
        <p class="muted comment-meta">{{ c.author_email }} · {{ localTime(c.created_at) }}</p>
        <p class="comment-body">{{ c.body }}</p>
        <button v-if="c.can_delete" type="button" class="button-ghost comment-delete" :aria-label="`Delete comment by ${c.author_email}`" @click="onDelete(c.id)">
          Delete
        </button>
      </li>
    </ul>
    <form v-if="canWrite" class="comment-form" @submit.prevent="onAdd">
      <textarea v-model="draft" name="comment" rows="2" maxlength="4000" aria-label="Write a comment" />
      <button type="submit" class="button-secondary comment-add" :disabled="!draft.trim() || sending">Comment</button>
    </form>
  </section>
</template>
