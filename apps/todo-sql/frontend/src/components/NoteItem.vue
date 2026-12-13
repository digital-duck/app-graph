<script setup lang="ts">
import { computed, ref } from 'vue';
import { KIND_NAMES } from '../notesApi';
import type { Note } from '../notesApi';
import { noteComments } from '../commentsApi';
import CommentThread from './CommentThread.vue';
import { noteContacts } from '../linksApi';
import ContactLinks from './ContactLinks.vue';

const props = defineProps<{ note: Note }>();
const emit = defineEmits<{ edit: [note: Note]; remove: [note: Note] }>();

const showComments = ref<boolean>(false);
const showContacts = ref<boolean>(false);

const link = computed<string>(() => {
  const url = props.note.url;
  return url !== null && /^https?:\/\//i.test(url) ? url : '';
});

const host = computed<string>(() => {
  if (link.value === '') return '';
  try {
    return new URL(link.value).hostname;
  } catch {
    return '';
  }
});
</script>

<template>
  <li class="row note-item" :data-kind="note.kind">
    <div class="row-main">
      <span class="badge note-kind">{{ KIND_NAMES[note.kind] }}</span>
      <a
        v-if="link"
        class="note-title note-link"
        :href="link"
        target="_blank"
        rel="noopener noreferrer"
      >{{ note.title }}</a>
      <span v-else class="note-title">{{ note.title }}</span>
      <span v-if="host" class="muted note-host">{{ host }}</span>
      <p class="muted note-meta">
        <span v-if="note.author" class="note-author">{{ note.author }} · </span>
        <span class="note-scope">{{ note.project_name ?? 'Personal' }}</span>
        <span v-if="note.project_id !== null"> · {{ note.owner_email }}</span>
      </p>
      <p v-if="note.body" class="note-body">{{ note.body }}</p>
      <span v-for="tag in note.tags" :key="tag" class="badge tag">{{ tag }}</span>
      <button
        type="button"
        class="button-ghost note-contacts"
        :aria-expanded="showContacts"
        @click="showContacts = !showContacts"
      >
        {{ showContacts ? 'Hide contacts' : 'Contacts' }}
      </button>
      <ContactLinks v-if="showContacts" :path="noteContacts(note.id)" />
      <button
        type="button"
        class="button-ghost note-discuss"
        :aria-expanded="showComments"
        @click="showComments = !showComments"
      >
        {{ showComments ? 'Hide comments' : 'Comments' }}
      </button>
      <CommentThread v-if="showComments" :path="noteComments(note.id)" />
    </div>
    <div v-if="note.can_edit" class="actions">
      <button type="button" class="button-secondary note-edit" @click="emit('edit', note)">Edit</button>
      <button
        type="button"
        class="button-ghost note-delete"
        :aria-label="`Delete ${note.title}`"
        @click="emit('remove', note)"
      >
        Delete
      </button>
    </div>
  </li>
</template>