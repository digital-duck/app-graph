<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { addComment, deleteComment, listComments } from '../commentsApi';
import type { Comment } from '../commentsApi';
import { localTime } from '../dates';

const props = defineProps<{ path: string }>();
const emit = defineEmits<{ changed: [] }>();

const comments = ref<Comment[]>([]);
const canWrite = ref<boolean>(false);
const loading = ref<boolean>(true);
const error = ref<string>('');
const draft = ref<string>('');
const sending = ref<boolean>(false);

const trimmedDraft = computed<string>(() => draft.value.trim());

async function load(): Promise<void> {
  const requestedPath = props.path;
  comments.value = [];
  canWrite.value = false;
  draft.value = '';
  error.value = '';
  loading.value = true;
  try {
    const result = await listComments(requestedPath);
    if (requestedPath !== props.path) return;
    comments.value = result.items;
    canWrite.value = result.can_write;
    loading.value = false;
  } catch {
    if (requestedPath !== props.path) return;
    error.value = 'Could not load the comments.';
    loading.value = false;
  }
}

async function submit(): Promise<void> {
  const body = trimmedDraft.value;
  if (body === '' || sending.value) return;
  const requestedPath = props.path;
  sending.value = true;
  try {
    const created = await addComment(requestedPath, body);
    if (requestedPath !== props.path) return;
    comments.value = [...comments.value, created];
    draft.value = '';
    error.value = '';
    emit('changed');
  } catch {
    if (requestedPath !== props.path) return;
    error.value = 'Could not add the comment.';
  } finally {
    sending.value = false;
  }
}

async function remove(id: number): Promise<void> {
  const requestedPath = props.path;
  try {
    await deleteComment(requestedPath, id);
    if (requestedPath !== props.path) return;
    comments.value = comments.value.filter((comment) => comment.id !== id);
    error.value = '';
    emit('changed');
  } catch {
    if (requestedPath !== props.path) return;
    error.value = 'Could not delete the comment.';
  }
}

onMounted(load);
watch(() => props.path, load);
</script>

<template>
  <section class="comments">
    <h3 class="editor-heading">Comments</h3>
    <p v-if="error" class="page-error comment-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <p v-else-if="comments.length === 0" class="muted comment-empty">No comments yet.</p>
    <ul v-else class="comment-list">
      <li v-for="comment in comments" :key="comment.id" class="comment">
        <p class="muted comment-meta">{{ comment.author_email }} · {{ localTime(comment.created_at) }}</p>
        <p class="comment-body">{{ comment.body }}</p>
        <button
          v-if="comment.can_delete"
          type="button"
          class="button-ghost comment-delete"
          :aria-label="`Delete comment by ${comment.author_email}`"
          @click="remove(comment.id)"
        >
          Delete
        </button>
      </li>
    </ul>
    <form v-if="canWrite" class="comment-form" @submit.prevent="submit">
      <textarea
        v-model="draft"
        name="comment"
        rows="2"
        maxlength="4000"
        aria-label="Write a comment"
      ></textarea>
      <button type="submit" class="button-secondary comment-add" :disabled="trimmedDraft === '' || sending">
        Comment
      </button>
    </form>
  </section>
</template>