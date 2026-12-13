<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import {
  KINDS,
  KIND_NAMES,
  createNote,
  deleteNote,
  listNoteTags,
  listNotes,
  updateNote,
} from '../notesApi'
import type { Note, NoteInput, NoteKind } from '../notesApi'
import { listProjects } from '../projectsApi'
import type { Project } from '../projectsApi'
import NoteForm from '../components/NoteForm.vue'
import NoteItem from '../components/NoteItem.vue'

const PAGE = 20

const filters = reactive<{ q: string; kind: NoteKind | ''; tag: string; scope: string | number }>({
  q: '',
  kind: '',
  tag: '',
  scope: '',
})
const projects = ref<Project[]>([])
const tags = ref<string[]>([])
const notes = ref<Note[]>([])
const total = ref(0)
const offset = ref(0)
const loading = ref(true)
const error = ref('')
const adding = ref(false)
const editing = ref<Note | null>(null)

async function run() {
  loading.value = true
  try {
    const page = await listNotes({
      q: filters.q,
      kind: filters.kind,
      tag: filters.tag,
      personal: filters.scope === 'personal',
      projectId: typeof filters.scope === 'number' ? filters.scope : null,
      limit: PAGE,
      offset: offset.value,
    })
    notes.value = page.items
    total.value = page.total
    error.value = ''
  } catch {
    error.value = 'Could not load notes. Is the backend running?'
  } finally {
    loading.value = false
  }
}

async function loadTags() {
  try {
    tags.value = await listNoteTags()
  } catch {
    tags.value = []
  }
}

onMounted(async () => {
  try {
    projects.value = await listProjects()
  } catch {
    projects.value = []
  }
  await Promise.all([run(), loadTags()])
})

function search() {
  offset.value = 0
  void run()
}

function startAdding() {
  editing.value = null
  adding.value = true
}

function startEditing(note: Note) {
  adding.value = false
  editing.value = note
}

function closeForm() {
  adding.value = false
  editing.value = null
}

async function save(input: NoteInput) {
  try {
    if (editing.value) {
      await updateNote(editing.value.id, input)
    } else {
      await createNote(input)
    }
  } catch {
    error.value = 'Could not save the note.'
    return
  }
  closeForm()
  await Promise.all([run(), loadTags()])
}

async function remove(note: Note) {
  try {
    await deleteNote(note.id)
  } catch {
    error.value = 'Could not delete the note.'
    return
  }
  if (notes.value.length === 1 && offset.value > 0) offset.value -= PAGE
  await run()
}

function move(step: number) {
  offset.value = Math.max(0, offset.value + step)
  void run()
}

function editableProjects(): Project[] {
  return projects.value.filter((project) => project.role !== 'viewer')
}
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Notes</h1>
      <button
        v-if="!adding && !editing"
        type="button"
        class="button-primary note-new"
        @click="startAdding"
      >
        <span class="btn-icon" aria-hidden="true">+</span><span class="btn-label">New note</span>
      </button>
    </header>

    <section v-if="adding || editing" class="panel note-editor">
      <NoteForm
        :key="editing?.id ?? 'new'"
        :note="editing"
        :projects="editableProjects()"
        @save="save"
        @cancel="closeForm"
      />
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent="search">
        <label class="field">
          Words
          <input v-model="filters.q" name="q" type="text" maxlength="200" />
        </label>
        <select v-model="filters.kind" name="kind" aria-label="Kind">
          <option value="">Any kind</option>
          <option v-for="kind in KINDS" :key="kind" :value="kind">{{ KIND_NAMES[kind] }}</option>
        </select>
        <label class="field">
          Where
          <select v-model="filters.scope" name="scope">
            <option value="">Everywhere</option>
            <option value="personal">Personal</option>
            <option v-for="project in projects" :key="project.id" :value="project.id">
              {{ project.name }}
            </option>
          </select>
        </label>
        <select v-if="tags.length" v-model="filters.tag" name="tag" aria-label="Tag">
          <option value="">Any tag</option>
          <option v-for="tag in tags" :key="tag" :value="tag">{{ tag }}</option>
        </select>
        <button type="submit" class="button-primary">
          <span class="btn-icon" aria-hidden="true">🔍</span><span class="btn-label">Search</span>
        </button>
      </form>
    </section>

    <section class="panel note-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="muted">Loading…</p>
      <template v-else>
        <p class="muted note-count">
          {{ total === 0 ? '0 notes' : `${offset + 1}–${offset + notes.length} of ${total}` }}
        </p>
        <p v-if="notes.length === 0" class="empty">
          No notes yet. Add a thought, an article, a video or a book.
        </p>
        <ul v-else class="rows">
          <NoteItem
            v-for="note in notes"
            :key="note.id"
            :note="note"
            @edit="startEditing"
            @remove="remove"
          />
        </ul>
        <div v-if="total > PAGE" class="actions">
          <button
            type="button"
            class="button-secondary note-prev"
            :disabled="offset === 0"
            @click="move(-PAGE)"
          >
            Previous
          </button>
          <button
            type="button"
            class="button-secondary note-next"
            :disabled="offset + PAGE >= total"
            @click="move(PAGE)"
          >
            Next
          </button>
        </div>
      </template>
    </section>
  </main>
</template>