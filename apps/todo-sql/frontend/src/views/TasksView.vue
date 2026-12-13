<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { listProjects } from '../projectsApi'
import type { Project } from '../projectsApi'
import { listTags } from '../searchApi'
import {
  PRIORITY_NAMES,
  STATUSES,
  STATUS_NAMES,
  createPersonalTask,
  createTask,
  deletePersonalTask,
  listMyTasks,
  updatePersonalTask,
  updateTask,
} from '../tasksApi'
import type { MyTask, TaskStatus } from '../tasksApi'

const priorities = Object.keys(PRIORITY_NAMES).map(Number)

const projects = ref<Project[]>([])
const tags = ref<string[]>([])
const tasks = ref<MyTask[]>([])
const loaded = ref(false)
const error = ref('')

const q = ref('')
const scope = ref<'' | 'personal' | number>('')
const status = ref<TaskStatus | ''>('')
const tag = ref('')
const mine = ref(false)
const showDone = ref(false)

const adding = ref(false)
const newTitle = ref('')
const newProject = ref<number | null>(null)
const newPriority = ref(2)
const newDue = ref('')
const newText = ref('')

const editingId = ref<number | null>(null)
const editTitle = ref('')
const editStatus = ref<TaskStatus>('backlog')
const editPriority = ref(2)
const editDue = ref('')
const editText = ref('')
const editProject = ref<number | null>(null)

const writableProjects = computed(() => projects.value.filter((p) => p.role !== 'viewer'))
const showTagFilter = computed(() => typeof scope.value === 'number' && tags.value.length > 0)
const countLabel = computed(() =>
  tasks.value.length === 1 ? '1 task' : `${tasks.value.length} tasks`,
)

async function load(): Promise<void> {
  try {
    const result = await listMyTasks({
      assignedToMe: mine.value,
      personal: scope.value === 'personal',
      projectId: typeof scope.value === 'number' ? scope.value : null,
      status: status.value,
      q: q.value,
      tag: tag.value,
    })
    tasks.value =
      showDone.value || status.value === 'done'
        ? result
        : result.filter((t) => t.status !== 'done')
    error.value = ''
  } catch {
    error.value = 'Could not load tasks. Is the backend running?'
  } finally {
    loaded.value = true
  }
}

async function onScopeChange(): Promise<void> {
  tag.value = ''
  tags.value = []
  const chosen = scope.value
  const pending = typeof chosen === 'number' ? listTags(chosen).catch(() => []) : null
  void load()
  if (pending) {
    const result = await pending
    if (scope.value === chosen) tags.value = result
  }
}

function openEditor(): void {
  adding.value = true
}

function closeEditor(): void {
  adding.value = false
  newTitle.value = ''
  newProject.value = null
  newPriority.value = 2
  newDue.value = ''
  newText.value = ''
}

async function addTask(): Promise<void> {
  const title = newTitle.value.trim()
  if (!title) return
  const input = {
    title,
    description: newText.value.trim(),
    priority: newPriority.value,
    due_date: newDue.value || null,
  }
  try {
    if (newProject.value === null) await createPersonalTask(input)
    else await createTask(newProject.value, input)
  } catch {
    error.value = 'Could not add the task.'
    return
  }
  closeEditor()
  await load()
}

async function setStatus(task: MyTask, next: TaskStatus): Promise<void> {
  try {
    if (task.project_id === null) await updatePersonalTask(task.id, { status: next })
    else await updateTask(task.project_id, task.id, { status: next })
  } catch {
    error.value = 'Could not update the task.'
    return
  }
  await load()
}

function toggleDone(task: MyTask): Promise<void> {
  return setStatus(task, task.status === 'done' ? 'backlog' : 'done')
}

async function removeTask(task: MyTask): Promise<void> {
  try {
    await deletePersonalTask(task.id)
  } catch {
    error.value = 'Could not delete the task.'
    return
  }
  await load()
}

function startEdit(task: MyTask): void {
  editingId.value = task.id
  editTitle.value = task.title
  editStatus.value = task.status
  editPriority.value = task.priority
  editDue.value = task.due_date ?? ''
  editText.value = task.description
  editProject.value = null
}

function cancelEdit(): void {
  editingId.value = null
}

async function saveEdit(task: MyTask): Promise<void> {
  const title = editTitle.value.trim()
  if (!title) return
  const change = {
    title,
    description: editText.value.trim(),
    status: editStatus.value,
    priority: editPriority.value,
    due_date: editDue.value || null,
  }
  try {
    if (task.project_id === null) {
      await updatePersonalTask(
        task.id,
        editProject.value === null ? change : { ...change, project_id: editProject.value },
      )
    } else {
      await updateTask(task.project_id, task.id, change)
    }
  } catch {
    error.value = 'Could not save the task.'
    return
  }
  editingId.value = null
  await load()
}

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
      <button v-if="!adding" type="button" class="button-primary task-new" @click="openEditor">
        <span class="btn-icon" aria-hidden="true">+</span><span class="btn-label">New task</span>
      </button>
    </header>

    <p v-if="error" class="page-error" role="alert">{{ error }}</p>

    <section v-if="adding" class="panel task-editor">
      <form class="field-form task-add" @submit.prevent="addTask">
        <label class="field field-wide">
          <span>Title</span>
          <input v-model="newTitle" type="text" name="new-title" maxlength="200" required />
        </label>
        <label class="field">
          <span>Belongs to</span>
          <select v-model="newProject" name="new-project">
            <option :value="null">None (personal)</option>
            <option v-for="p in writableProjects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </label>
        <label class="field">
          <span>Priority</span>
          <select v-model.number="newPriority" name="new-priority">
            <option v-for="p in priorities" :key="p" :value="p">{{ PRIORITY_NAMES[p] }}</option>
          </select>
        </label>
        <label class="field">
          <span>Due</span>
          <input v-model="newDue" type="date" name="new-due" />
        </label>
        <label class="field field-wide">
          <span>Description</span>
          <textarea v-model="newText" name="new-text" maxlength="5000"></textarea>
        </label>
        <div class="actions">
          <button type="submit" class="button-primary task-add-save" :disabled="!newTitle.trim()">
            Add task
          </button>
          <button type="button" class="button-secondary task-add-cancel" @click="closeEditor">
            Cancel
          </button>
        </div>
      </form>
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent="load">
        <div class="search-row">
          <label class="field search-words">
            <span>Words</span>
            <input
              v-model="q"
              type="text"
              name="q"
              maxlength="200"
              placeholder="Title or description"
            />
          </label>
          <button type="submit" class="button-primary search-button">
            <span class="btn-icon" aria-hidden="true">🔍</span><span class="btn-label">Search</span>
          </button>
        </div>
        <div class="filter-row">
          <label class="field">
            <span>Where</span>
            <select v-model="scope" name="scope" @change="onScopeChange">
              <option value="">Everywhere</option>
              <option value="personal">Personal</option>
              <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
            </select>
          </label>
          <label class="field">
            <select v-model="status" name="status" aria-label="Status" @change="load">
              <option value="">Any status</option>
              <option v-for="s in STATUSES" :key="s" :value="s">{{ STATUS_NAMES[s] }}</option>
            </select>
          </label>
          <label v-if="showTagFilter" class="field">
            <select v-model="tag" name="tag" aria-label="Tag" @change="load">
              <option value="">Any tag</option>
              <option v-for="t in tags" :key="t" :value="t">{{ t }}</option>
            </select>
          </label>
          <label class="field search-mine">
            <input v-model="mine" type="checkbox" name="mine" @change="load" />
            <span>Assigned to me</span>
          </label>
          <label class="field search-mine">
            <input v-model="showDone" type="checkbox" name="show-done" @change="load" />
            <span>Show done</span>
          </label>
        </div>
      </form>
    </section>

    <section class="panel task-list">
      <p v-if="!loaded" class="muted">Loading…</p>
      <template v-else>
        <p class="muted task-count">{{ countLabel }}</p>
        <p v-if="tasks.length === 0" class="empty">No tasks to show. Add one before there is a project.</p>
        <ul v-else class="rows">
          <li
            v-for="task in tasks"
            :key="task.id"
            class="row task-row"
            :class="task.project_id === null ? 'personal-task' : 'project-task'"
            :data-status="task.status"
          >
            <form
              v-if="editingId === task.id"
              class="field-form task-edit"
              @submit.prevent="saveEdit(task)"
            >
              <label class="field field-wide">
                <span>Title</span>
                <input v-model="editTitle" type="text" name="edit-title" maxlength="200" required />
              </label>
              <label class="field">
                <span>Status</span>
                <select v-model="editStatus" name="edit-status">
                  <option v-for="s in STATUSES" :key="s" :value="s">{{ STATUS_NAMES[s] }}</option>
                </select>
              </label>
              <label class="field">
                <span>Priority</span>
                <select v-model.number="editPriority" name="edit-priority">
                  <option v-for="p in priorities" :key="p" :value="p">{{ PRIORITY_NAMES[p] }}</option>
                </select>
              </label>
              <label class="field">
                <span>Due</span>
                <input v-model="editDue" type="date" name="edit-due" />
              </label>
              <label v-if="task.project_id === null" class="field">
                <span>Project</span>
                <select v-model="editProject" name="edit-project">
                  <option :value="null">None (personal)</option>
                  <option v-for="p in writableProjects" :key="p.id" :value="p.id">{{ p.name }}</option>
                </select>
              </label>
              <label class="field field-wide">
                <span>Description</span>
                <textarea v-model="editText" name="edit-text" maxlength="5000"></textarea>
              </label>
              <div class="actions">
                <button type="submit" class="button-primary task-save">Save</button>
                <button type="button" class="button-secondary task-cancel" @click="cancelEdit">
                  Cancel
                </button>
              </div>
            </form>
            <template v-else>
              <div class="row-main">
                <input
                  type="checkbox"
                  class="task-check task-done-box"
                  :checked="task.status === 'done'"
                  :disabled="task.role === 'viewer'"
                  :aria-label="`Done: ${task.title}`"
                  @change="toggleDone(task)"
                />
                <span class="note-title" :class="{ 'task-done': task.status === 'done' }">{{
                  task.title
                }}</span>
                <RouterLink
                  v-if="task.project_id !== null"
                  class="muted task-project"
                  :to="`/projects/${task.project_id}`"
                  >{{ task.project_name }}</RouterLink
                >
                <span v-else class="muted task-project">Personal</span>
                <span v-if="task.status === 'in_progress'" class="badge task-status-badge">{{
                  STATUS_NAMES[task.status]
                }}</span>
                <span v-if="task.due_date" class="muted task-due">due {{ task.due_date }}</span>
                <span class="badge">{{ PRIORITY_NAMES[task.priority] }}</span>
                <span v-if="task.blocked" class="badge badge-blocked">blocked</span>
                <span v-if="task.assignee_email" class="muted">{{ task.assignee_email }}</span>
                <p v-if="task.description" class="muted task-details">{{ task.description }}</p>
              </div>
              <div v-if="task.role !== 'viewer'" class="actions">
                <button
                  type="button"
                  class="button-secondary task-edit-button"
                  :aria-label="`Edit ${task.title}`"
                  @click="startEdit(task)"
                >
                  Edit
                </button>
                <button
                  v-if="task.project_id === null"
                  type="button"
                  class="button-ghost task-delete"
                  :aria-label="`Delete ${task.title}`"
                  @click="removeTask(task)"
                >
                  Delete
                </button>
              </div>
            </template>
          </li>
        </ul>
      </template>
    </section>
  </main>
</template>