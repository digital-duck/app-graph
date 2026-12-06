<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { createNote, deleteNote, listNotes, setNoteDone } from '../notesApi'
import type { Note } from '../notesApi'
import { PRIORITY_NAMES, STATUSES, STATUS_NAMES, listMyTasks, updateTask } from '../tasksApi'
import type { MyTask, TaskStatus } from '../tasksApi'

// quick tasks: notes of kind task, with or without a project; project tasks: from every project I belong to
const filters = reactive({ showDone: false, mine: true, status: '' as '' | TaskStatus })
const quick = ref<Note[]>([])
const tasks = ref<MyTask[]>([])
const title = ref<string>('')
const error = ref<string>('')
const loading = ref<boolean>(true)

async function load() {
  try {
    const [notes, mine] = await Promise.all([
      listNotes({ kind: 'task', done: filters.showDone ? undefined : false, limit: 100 }),
      listMyTasks({ assignedToMe: filters.mine, status: filters.status }),
    ])
    quick.value = notes.items
    tasks.value = filters.showDone || filters.status === 'done' ? mine : mine.filter((t) => t.status !== 'done')
    error.value = ''
  } catch {
    error.value = 'Could not load tasks. Is the backend running?'
  }
  loading.value = false
}

async function guarded(action: () => Promise<unknown>, failure: string) {
  try {
    await action()
  } catch {
    error.value = failure
    return
  }
  await load()
}

async function add() {
  const text = title.value.trim()
  if (!text) return
  await guarded(() => createNote({ title: text, kind: 'task', body: '', url: null, author: '', tags: [], projectId: null }), 'Could not add the task.')
  if (!error.value) title.value = ''
}

const tick = (note: Note) => guarded(() => setNoteDone(note.id, !note.done), 'Could not update the task.')
const drop = (note: Note) => guarded(() => deleteNote(note.id), 'Could not delete the task.')
const move = (task: MyTask) =>
  guarded(() => updateTask(task.project_id, task.id, { status: task.status === 'done' ? 'backlog' : 'done' }), 'Could not update the task.')
const setStatus = (task: MyTask, status: TaskStatus) => guarded(() => updateTask(task.project_id, task.id, { status }), 'Could not update the task.')

const writable = (task: MyTask) => task.role !== 'viewer'

onMounted(load)
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Tasks</h1>
    </header>

    <section class="panel">
      <form class="quick-add" @submit.prevent="add">
        <input v-model="title" name="quick-title" type="text" maxlength="200" autocomplete="off" aria-label="Quick task" placeholder="Add a quick task: no project needed" />
        <button type="submit" class="button-primary quick-add-button" :disabled="!title.trim()">Add</button>
      </form>
    </section>

    <section class="panel">
      <div class="field-form search-form">
        <label class="field">
          Project tasks
          <select v-model="filters.mine" name="mine" @change="load">
            <option :value="true">Assigned to me</option>
            <option :value="false">All in my projects</option>
          </select>
        </label>
        <label class="field">
          Status
          <select v-model="filters.status" name="status" @change="load">
            <option value="">Any status</option>
            <option v-for="s in STATUSES" :key="s" :value="s">{{ STATUS_NAMES[s] }}</option>
          </select>
        </label>
        <label class="field">
          <span><input v-model="filters.showDone" name="show-done" type="checkbox" @change="load" /> Show done</span>
        </label>
      </div>
    </section>

    <p v-if="error" class="page-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <template v-else>
      <section class="panel quick-tasks">
        <h2>Quick tasks</h2>
        <p v-if="quick.length === 0" class="empty">Nothing here. Jot one down above before it is a project.</p>
        <ul v-else class="rows">
          <li v-for="n in quick" :key="n.id" class="row task-row quick-task">
            <div class="row-main">
              <input type="checkbox" class="quick-done" :checked="n.done" :disabled="!n.can_edit" :aria-label="`Done: ${n.title}`" @change="tick(n)" />
              <span class="note-title" :class="{ 'task-done': n.done }">{{ n.title }}</span>
              <span class="muted">{{ n.project_name ?? 'Personal' }}</span>
            </div>
            <div v-if="n.can_edit" class="actions">
              <button type="button" class="button-ghost quick-delete" :aria-label="`Delete ${n.title}`" @click="drop(n)">Delete</button>
            </div>
          </li>
        </ul>
      </section>

      <section class="panel project-tasks">
        <h2>Project tasks</h2>
        <p v-if="tasks.length === 0" class="empty">No tasks to show.</p>
        <ul v-else class="rows">
          <li v-for="t in tasks" :key="`${t.project_id}-${t.id}`" class="row task-row project-task" :data-status="t.status">
            <div class="row-main">
              <input type="checkbox" class="project-done" :checked="t.status === 'done'" :disabled="!writable(t)" :aria-label="`Done: ${t.title}`" @change="move(t)" />
              <span class="note-title" :class="{ 'task-done': t.status === 'done' }">{{ t.title }}</span>
              <RouterLink class="muted task-project" :to="`/projects/${t.project_id}`">{{ t.project_name }}</RouterLink>
              <span v-if="t.due_date" class="muted task-due">due {{ t.due_date }}</span>
              <span class="badge">{{ PRIORITY_NAMES[t.priority] }}</span>
              <span v-if="t.blocked" class="badge badge-blocked">blocked</span>
              <span v-if="t.assignee_email" class="muted">{{ t.assignee_email }}</span>
            </div>
            <div v-if="writable(t)" class="actions">
              <select :value="t.status" class="project-status" :aria-label="`Status of ${t.title}`" @change="setStatus(t, ($event.target as HTMLSelectElement).value as TaskStatus)">
                <option v-for="s in STATUSES" :key="s" :value="s">{{ STATUS_NAMES[s] }}</option>
              </select>
            </div>
          </li>
        </ul>
      </section>
    </template>
  </main>
</template>
