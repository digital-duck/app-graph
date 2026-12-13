<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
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

const filters = reactive<{ q: string; kind: NoteKind | ''; tag: string; scope: '' | 'personal' | number }>({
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

const writableProjects = computed(() => projects.value.filter((project) => project.role !== 'viewer'))
const editorOpen = computed(() => adding.value || editing.value !== null)
const lastPage = computed(() => offset.value + PAGE >= total.value)
const countText = computed(() =>
  total.value === 0 ? '0 notes' : `${offset.value + 1}–${offset.value + notes.value.length} of ${total.value}`,
)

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

function search() {
  offset.value = 0
  run()
}

function startAdding() {
  editing.value = null
  adding.value = true
}

function startEditing(note: Note) {
  adding.value = false
  editing.value = note
}

function closeEditor() {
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
  closeEditor()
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

function previous() {
  offset.value = Math.max(0, offset.value - PAGE)
  run()
}

function next() {
  offset.value += PAGE
  run()
}

onMounted(async () => {
  try {
    projects.value = await listProjects()
  } catch {
    projects.value = []
  }
  await Promise.all([run(), loadTags()])
})
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Notes</h1>
      <button v-if="!editorOpen" type="button" class="button-primary note-new" @click="startAdding">
        <span class="btn-icon" aria-hidden="true">+</span><span class="btn-label">New note</span>
      </button>
    </header>

    <section v-if="editorOpen" class="panel note-editor">
      <NoteForm
        :key="editing?.id ?? 'new'"
        :note="editing"
        :projects="writableProjects"
        @save="save"
        @cancel="closeEditor"
      />
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent="search">
        <div class="search-row">
          <label class="field search-words">
            Words
            <input v-model="filters.q" name="q" type="text" maxlength="200" />
          </label>
          <button type="submit" class="button-primary search-button">
            <span class="btn-icon" aria-hidden="true">🔍</span><span class="btn-label">Search</span>
          </button>
        </div>
        <div class="filter-row">
          <label class="field">
            Kind
            <select v-model="filters.kind" name="kind">
              <option value="">Any kind</option>
              <option v-for="kind in KINDS" :key="kind" :value="kind">{{ KIND_NAMES[kind] }}</option>
            </select>
          </label>
          <label class="field">
            Where
            <select v-model="filters.scope" name="scope">
              <option value="">Everywhere</option>
              <option value="personal">Personal</option>
              <option v-for="project in projects" :key="project.id" :value="project.id">{{ project.name }}</option>
            </select>
          </label>
          <label v-if="tags.length > 0" class="field">
            Tag
            <select v-model="filters.tag" name="tag">
              <option value="">Any tag</option>
              <option v-for="tag in tags" :key="tag" :value="tag">{{ tag }}</option>
            </select>
          </label>
        </div>
      </form>
    </section>

    <section class="panel note-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="muted">Loading…</p>
      <template v-else>
        <p class="muted note-count">{{ countText }}</p>
        <p v-if="notes.length === 0" class="empty">No notes yet. Add a thought, an article, a video or a book.</p>
        <ul v-else class="rows">
          <NoteItem v-for="note in notes" :key="note.id" :note="note" @edit="startEditing" @remove="remove" />
        </ul>
      </template>
      <div v-if="total > PAGE" class="actions">
        <button type="button" class="button-secondary note-prev" :disabled="offset === 0" @click="previous">
          Previous
        </button>
        <button type="button" class="button-secondary note-next" :disabled="lastPage" @click="next">Next</button>
      </div>
    </section>
  </main>
</template>