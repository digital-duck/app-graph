<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { listProjects } from '../projectsApi'
import type { Project } from '../projectsApi'
import { PRIORITY_NAMES, STATUSES, STATUS_NAMES, createPersonalTask, deletePersonalTask, listMyTasks, updatePersonalTask, updateTask } from '../tasksApi'
import type { MyTask, TaskStatus } from '../tasksApi'

// one list of tasks: those of my projects and my personal ones (a task need not belong to a project)
type Scope = 'mine' | 'all' | 'personal'
const filters = reactive({ scope: 'mine' as Scope, status: '' as '' | TaskStatus, showDone: false })
const tasks = ref<MyTask[]>([])
const projects = ref<Project[]>([])
const title = ref<string>('')
const error = ref<string>('')
const loading = ref<boolean>(true)
// the row being edited ('PROJECT-ID', PROJECT empty for a personal task) and its form
const editing = ref<string>('')
const draft = reactive({ title: '', description: '', status: 'backlog' as TaskStatus, priority: 2, due_date: '', project_id: null as number | null })

const keyOf = (t: MyTask) => `${t.project_id ?? ''}-${t.id}`
const writable = (t: MyTask) => t.role !== 'viewer'
const movable = () => projects.value.filter((p) => p.role !== 'viewer')

async function load() {
  try {
    const all = await listMyTasks({ assignedToMe: filters.scope === 'mine', personal: filters.scope === 'personal', status: filters.status })
    tasks.value = filters.showDone || filters.status === 'done' ? all : all.filter((t) => t.status !== 'done')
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
  await guarded(() => createPersonalTask({ title: text }), 'Could not add the task.')
  if (!error.value) title.value = ''
}

const toggle = (t: MyTask) => setStatus(t, t.status === 'done' ? 'backlog' : 'done')

function setStatus(t: MyTask, status: TaskStatus) {
  return guarded(
    () => (t.project_id === null ? updatePersonalTask(t.id, { status }) : updateTask(t.project_id, t.id, { status })),
    'Could not update the task.',
  )
}

function edit(t: MyTask) {
  editing.value = keyOf(t)
  Object.assign(draft, { title: t.title, description: t.description, status: t.status, priority: t.priority, due_date: t.due_date ?? '', project_id: null })
}

async function save(t: MyTask) {
  const text = draft.title.trim()
  if (!text) return
  const change = { title: text, description: draft.description, status: draft.status, priority: draft.priority, due_date: draft.due_date || null }
  await guarded(
    () =>
      t.project_id === null
        ? updatePersonalTask(t.id, draft.project_id === null ? change : { ...change, project_id: draft.project_id })
        : updateTask(t.project_id, t.id, change),
    'Could not save the task.',
  )
  if (!error.value) editing.value = ''
}

const drop = (t: MyTask) => guarded(() => deletePersonalTask(t.id), 'Could not delete the task.')

onMounted(async () => {
  try {
    projects.value = await listProjects()
  } catch {
    projects.value = []
  }
  await load()
})
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Tasks</h1>
    </header>

    <section class="panel">
      <form class="quick-add" @submit.prevent="add">
        <input v-model="title" name="quick-title" type="text" maxlength="200" autocomplete="off" aria-label="Quick task" placeholder="Add a task: no project needed" />
        <button type="submit" class="button-primary quick-add-button" :disabled="!title.trim()">Add</button>
      </form>
    </section>

    <section class="panel">
      <div class="field-form search-form">
        <label class="field">
          Show
          <select v-model="filters.scope" name="scope" @change="load">
            <option value="mine">Mine: assigned to me and personal</option>
            <option value="all">All in my projects, and personal</option>
            <option value="personal">Personal only</option>
          </select>
        </label>
        <label class="field">
          Status
          <select v-model="filters.status" name="status" @change="load">
            <option value="">Any status</option>
            <option v-for="s in STATUSES" :key="s" :value="s">{{ STATUS_NAMES[s] }}</option>
          </select>
        </label>
        <label class="field search-mine">
          <span><input v-model="filters.showDone" name="show-done" type="checkbox" @change="load" /> Show done</span>
        </label>
      </div>
    </section>

    <p v-if="error" class="page-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <section v-else class="panel task-list">
      <p v-if="tasks.length === 0" class="empty">No tasks to show. Add one above before it is a project.</p>
      <ul v-else class="rows">
        <li v-for="t in tasks" :key="keyOf(t)" class="row task-row" :class="t.project_id === null ? 'personal-task' : 'project-task'" :data-status="t.status">
          <form v-if="editing === keyOf(t)" class="field-form task-edit" @submit.prevent="save(t)">
            <label class="field field-wide">
              Title
              <input v-model="draft.title" name="edit-title" type="text" maxlength="200" required autocomplete="off" />
            </label>
            <label class="field">
              Status
              <select v-model="draft.status" name="edit-status">
                <option v-for="s in STATUSES" :key="s" :value="s">{{ STATUS_NAMES[s] }}</option>
              </select>
            </label>
            <label class="field">
              Priority
              <select v-model.number="draft.priority" name="edit-priority">
                <option v-for="(name, value) in PRIORITY_NAMES" :key="value" :value="Number(value)">{{ name }}</option>
              </select>
            </label>
            <label class="field">
              Due date
              <input v-model="draft.due_date" name="edit-due" type="date" />
            </label>
            <label v-if="t.project_id === null" class="field">
              Project
              <select v-model="draft.project_id" name="edit-project">
                <option :value="null">None (personal)</option>
                <option v-for="p in movable()" :key="p.id" :value="p.id">{{ p.name }}</option>
              </select>
            </label>
            <label class="field field-wide">
              Description
              <textarea v-model="draft.description" name="edit-text" rows="3" maxlength="5000"></textarea>
            </label>
            <div class="actions field-wide">
              <button type="submit" class="button-primary task-save">Save</button>
              <button type="button" class="button-secondary task-cancel" @click="editing = ''">Cancel</button>
            </div>
          </form>
          <template v-else>
            <div class="row-main">
              <input type="checkbox" class="task-check task-done-box" :checked="t.status === 'done'" :disabled="!writable(t)" :aria-label="`Done: ${t.title}`" @change="toggle(t)" />
              <span class="note-title" :class="{ 'task-done': t.status === 'done' }">{{ t.title }}</span>
              <RouterLink v-if="t.project_id !== null" class="muted task-project" :to="`/projects/${t.project_id}`">{{ t.project_name }}</RouterLink>
              <span v-else class="muted task-project">Personal</span>
              <span v-if="t.status === 'in_progress'" class="badge task-status-badge">{{ STATUS_NAMES[t.status] }}</span>
              <span v-if="t.due_date" class="muted task-due">due {{ t.due_date }}</span>
              <span class="badge">{{ PRIORITY_NAMES[t.priority] }}</span>
              <span v-if="t.blocked" class="badge badge-blocked">blocked</span>
              <span v-if="t.assignee_email" class="muted">{{ t.assignee_email }}</span>
              <p v-if="t.description" class="muted task-details">{{ t.description }}</p>
            </div>
            <div v-if="writable(t)" class="actions">
              <button type="button" class="button-secondary task-edit-button" :aria-label="`Edit ${t.title}`" @click="edit(t)">Edit</button>
              <button v-if="t.project_id === null" type="button" class="button-ghost task-delete" :aria-label="`Delete ${t.title}`" @click="drop(t)">Delete</button>
            </div>
          </template>
        </li>
      </ul>
    </section>
  </main>
</template>
