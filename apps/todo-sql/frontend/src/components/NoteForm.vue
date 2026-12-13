<script setup lang="ts">
import { ref } from 'vue'
import { KINDS, KIND_NAMES } from '../notesApi'
import type { Note, NoteInput, NoteKind } from '../notesApi'
import type { Project } from '../projectsApi'

const props = defineProps<{
  note?: Note | null
  projects: Project[]
}>()

const emit = defineEmits<{
  save: [input: NoteInput]
  cancel: []
}>()

const kind = ref<NoteKind>(props.note?.kind ?? 'note')
const title = ref(props.note?.title ?? '')
const url = ref(props.note?.url ?? '')
const author = ref(props.note?.author ?? '')
const body = ref(props.note?.body ?? '')
const tags = ref(props.note ? props.note.tags.join(', ') : '')
const projectId = ref<number | null>(props.note?.project_id ?? null)

function submit() {
  const trimmedTitle = title.value.trim()
  if (!trimmedTitle) return
  const trimmedUrl = url.value.trim()
  emit('save', {
    title: trimmedTitle,
    kind: kind.value,
    body: body.value,
    url: trimmedUrl || null,
    author: author.value.trim(),
    tags: tags.value
      .split(',')
      .map((tag) => tag.trim())
      .filter((tag) => tag !== ''),
    projectId: projectId.value,
  })
}
</script>

<template>
  <form class="field-form note-form" @submit.prevent="submit">
    <label class="field">
      Kind
      <select v-model="kind" name="kind">
        <option v-for="option in KINDS" :key="option" :value="option">{{ KIND_NAMES[option] }}</option>
      </select>
    </label>
    <label class="field">
      Title
      <input v-model="title" name="title" type="text" maxlength="200" required />
    </label>
    <label class="field field-wide">
      Address
      <input v-model="url" name="url" type="url" maxlength="2000" placeholder="https://" />
    </label>
    <label class="field">
      Author
      <input v-model="author" name="author" type="text" />
    </label>
    <label class="field field-wide">
      Notes
      <textarea v-model="body" name="body" rows="5" maxlength="20000"></textarea>
    </label>
    <label class="field">
      Tags
      <input v-model="tags" name="tags" type="text" placeholder="comma, separated" />
    </label>
    <label v-if="!props.note" class="field">
      Belongs to
      <select v-model="projectId" name="project">
        <option :value="null">Personal (only me)</option>
        <option v-for="project in props.projects" :key="project.id" :value="project.id">{{ project.name }}</option>
      </select>
    </label>
    <div class="actions">
      <button type="submit" class="button-primary">{{ props.note ? 'Save' : 'Add note' }}</button>
      <button type="button" class="button-secondary note-cancel" @click="emit('cancel')">Cancel</button>
    </div>
  </form>
</template>