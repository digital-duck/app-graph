<script setup lang="ts">
import { computed, ref } from 'vue'
import { noteComments } from '../commentsApi'
import { noteContacts } from '../linksApi'
import { KIND_NAMES } from '../notesApi'
import type { Note } from '../notesApi'
import CommentThread from './CommentThread.vue'
import ContactLinks from './ContactLinks.vue'

const props = defineProps<{
  note: Note
}>()

const emit = defineEmits<{
  edit: [note: Note]
  remove: [note: Note]
  toggle: [note: Note]
}>()

// only web addresses become links, whatever the server holds
const link = computed(() => (props.note.url && /^https?:\/\//i.test(props.note.url) ? props.note.url : null))
const discussing = ref<boolean>(false)
const linking = ref<boolean>(false)
const host = computed(() => {
  try {
    return link.value ? new URL(link.value).hostname : ''
  } catch {
    return ''
  }
})
</script>

<template>
  <li class="row note-item" :data-kind="note.kind">
    <div class="row-main">
      <span class="badge note-kind">{{ KIND_NAMES[note.kind] }}</span>
      <input
        v-if="note.kind === 'task'"
        type="checkbox"
        class="note-done"
        :checked="note.done"
        :disabled="!note.can_edit"
        :aria-label="`Done: ${note.title}`"
        @change="emit('toggle', note)"
      />
      <a v-if="link" class="note-title note-link" :href="link" target="_blank" rel="noopener noreferrer">{{ note.title }}</a>
      <span v-else class="note-title" :class="{ 'task-done': note.kind === 'task' && note.done }">{{ note.title }}</span>
      <span v-if="host" class="muted note-host">{{ host }}</span>
      <p class="muted note-meta">
        <span v-if="note.author" class="note-author">{{ note.author }} · </span>
        <span class="note-scope">{{ note.project_name ?? 'Personal' }}</span>
        <span v-if="note.project_name"> · {{ note.owner_email }}</span>
      </p>
      <p v-if="note.body" class="note-body">{{ note.body }}</p>
      <span v-for="t in note.tags" :key="t" class="badge tag">{{ t }}</span>
      <button type="button" class="button-ghost note-discuss" :aria-expanded="discussing" @click="discussing = !discussing">
        {{ discussing ? 'Hide comments' : 'Comments' }}
      </button>
      <button type="button" class="button-ghost note-contacts" :aria-expanded="linking" @click="linking = !linking">
        {{ linking ? 'Hide contacts' : 'Contacts' }}
      </button>
      <ContactLinks v-if="linking" :path="noteContacts(note.id)" />
      <CommentThread v-if="discussing" :path="noteComments(note.id)" />
    </div>
    <div v-if="note.can_edit" class="actions">
      <button type="button" class="button-secondary note-edit" @click="emit('edit', note)">Edit</button>
      <button type="button" class="button-ghost note-delete" :aria-label="`Delete ${note.title}`" @click="emit('remove', note)">Delete</button>
    </div>
  </li>
</template>
