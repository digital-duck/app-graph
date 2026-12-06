<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import NoteForm from '../components/NoteForm.vue'
import NoteItem from '../components/NoteItem.vue'
import { KINDS, KIND_NAMES, createNote, deleteNote, listNoteTags, listNotes, setNoteDone, updateNote } from '../notesApi'
import type { Note, NoteInput } from '../notesApi'
import { listProjects } from '../projectsApi'
import type { Project } from '../projectsApi'

const PAGE = 20

// scope: '' every note I can see, 'personal' mine alone, otherwise a project id
const filters = reactive({ q: '', kind: '' as '' | (typeof KINDS)[number], tag: '', scope: '' as '' | 'personal' | number })
const projects = ref<Project[]>([])
const tags = ref<string[]>([])
const notes = ref<Note[]>([])
const total = ref<number>(0)
const offset = ref<number>(0)
const loading = ref<boolean>(true)
const error = ref<string>('')
const adding = ref<boolean>(false)
const editing = ref<Note | null>(null)

const writable = computed(() => projects.value.filter((p) => p.role !== 'viewer'))
const lastPage = computed(() => offset.value + PAGE >= total.value)
const shown = computed(() => (total.value === 0 ? '0 notes' : `${offset.value + 1}–${offset.value + notes.value.length} of ${total.value}`))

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
  }
  loading.value = false
}

async function loadTags() {
  try {
    tags.value = await listNoteTags()
  } catch {
    tags.value = []
  }
}

function submit() {
  offset.value = 0
  void run()
}

function turn(by: number) {
  offset.value = Math.max(0, offset.value + by * PAGE)
  void run()
}

async function save(input: NoteInput) {
  try {
    if (editing.value) await updateNote(editing.value.id, input)
    else await createNote(input)
  } catch {
    error.value = 'Could not save the note.'
    return
  }
  adding.value = false
  editing.value = null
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
  await Promise.all([run(), loadTags()])
}

async function toggle(note: Note) {
  try {
    await setNoteDone(note.id, !note.done)
  } catch {
    error.value = 'Could not update the task.'
    return
  }
  await run()
}

function edit(note: Note) {
  adding.value = false
  editing.value = note
}

function startAdding() {
  editing.value = null
  adding.value = true
}

function cancel() {
  adding.value = false
  editing.value = null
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
      <button v-if="!adding && !editing" type="button" class="button-primary note-new" @click="startAdding">New note</button>
    </header>

    <section v-if="adding || editing" class="panel note-editor">
      <NoteForm :key="editing?.id ?? 'new'" :note="editing" :projects="writable" @save="save" @cancel="cancel" />
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent="submit">
        <label class="field field-wide">
          Words
          <input v-model="filters.q" name="q" type="text" maxlength="200" autocomplete="off" placeholder="Title, notes, author or address" />
        </label>
        <label class="field">
          Kind
          <select v-model="filters.kind" name="kind">
            <option value="">Any kind</option>
            <option v-for="k in KINDS" :key="k" :value="k">{{ KIND_NAMES[k] }}</option>
          </select>
        </label>
        <label class="field">
          Where
          <select v-model="filters.scope" name="scope">
            <option value="">Everywhere</option>
            <option value="personal">Personal</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </label>
        <label v-if="tags.length > 0" class="field">
          Tag
          <select v-model="filters.tag" name="tag">
            <option value="">Any tag</option>
            <option v-for="t in tags" :key="t" :value="t">{{ t }}</option>
          </select>
        </label>
        <div class="actions">
          <button type="submit" class="button-primary">Search</button>
        </div>
      </form>
    </section>

    <section class="panel note-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="muted">Loading…</p>
      <template v-else>
        <p class="muted note-count">{{ shown }}</p>
        <p v-if="notes.length === 0" class="empty">No notes yet. Add a thought, an article, a video or a book.</p>
        <ul v-else class="rows">
          <NoteItem v-for="n in notes" :key="n.id" :note="n" @edit="edit" @remove="remove" @toggle="toggle" />
        </ul>
        <div v-if="total > PAGE" class="actions">
          <button type="button" class="button-secondary note-prev" :disabled="offset === 0" @click="turn(-1)">Previous</button>
          <button type="button" class="button-secondary note-next" :disabled="lastPage" @click="turn(1)">Next</button>
        </div>
      </template>
    </section>
  </main>
</template>
