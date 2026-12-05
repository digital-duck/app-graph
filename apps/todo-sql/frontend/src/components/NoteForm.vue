<script setup lang="ts">
import { reactive } from 'vue'
import { KINDS, KIND_NAMES } from '../notesApi'
import type { Note, NoteInput } from '../notesApi'
import type { Project } from '../projectsApi'

const props = defineProps<{
  // the note being edited; without one the form adds a note
  note?: Note | null
  // the projects a new note may belong to (those where the user can write)
  projects: Project[]
}>()

const emit = defineEmits<{
  save: [input: NoteInput]
  cancel: []
}>()

const form = reactive({
  kind: props.note?.kind ?? 'note',
  title: props.note?.title ?? '',
  url: props.note?.url ?? '',
  author: props.note?.author ?? '',
  body: props.note?.body ?? '',
  tags: (props.note?.tags ?? []).join(', '),
  projectId: props.note?.project_id ?? (null as number | null),
})

function submit() {
  const title = form.title.trim()
  if (!title) return
  emit('save', {
    title,
    kind: form.kind,
    body: form.body,
    url: form.url.trim() || null,
    author: form.author.trim(),
    tags: form.tags.split(',').map((t) => t.trim()).filter((t) => t),
    projectId: form.projectId,
  })
}
</script>

<template>
  <form class="field-form note-form" @submit.prevent="submit">
    <label class="field">
      Kind
      <select v-model="form.kind" name="kind">
        <option v-for="k in KINDS" :key="k" :value="k">{{ KIND_NAMES[k] }}</option>
      </select>
    </label>
    <label class="field field-wide">
      Title
      <input v-model="form.title" name="title" type="text" maxlength="200" required autocomplete="off" />
    </label>
    <label class="field field-wide">
      Address
      <input v-model="form.url" name="url" type="url" maxlength="2000" autocomplete="off" placeholder="https://" />
    </label>
    <label class="field">
      Author
      <input v-model="form.author" name="author" type="text" maxlength="200" autocomplete="off" />
    </label>
    <label class="field field-wide">
      Notes
      <textarea v-model="form.body" name="body" rows="5" maxlength="20000"></textarea>
    </label>
    <label class="field field-wide">
      Tags
      <input v-model="form.tags" name="tags" type="text" autocomplete="off" placeholder="comma, separated" />
    </label>
    <label v-if="!note" class="field">
      Belongs to
      <select v-model="form.projectId" name="project">
        <option :value="null">Personal (only me)</option>
        <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
      </select>
    </label>
    <div class="actions">
      <button type="submit" class="button-primary">{{ note ? 'Save' : 'Add note' }}</button>
      <button type="button" class="button-secondary note-cancel" @click="emit('cancel')">Cancel</button>
    </div>
  </form>
</template>
