<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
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

const adding = ref(false)
const newTitle = ref('')
const newProject = ref<number | null>(null)
const newPriority = ref(2)
const newDue = ref('')
const newText = ref('')

const query = ref('')
const scope = ref<'' | 'personal' | number>('')
const status = ref<TaskStatus | ''>('')
const tag = ref('')
const mine = ref(false)
const showDone = ref(false)

const editingId = ref<number | null>(null)
const editTitle = ref('')
const editStatus = ref<TaskStatus>('backlog')
const editPriority = ref(2)
const editDue = ref('')
const editProject = ref<number | null>(null)
const editText = ref('')

function writableProjects(): Project[] {
  return projects.value.filter((project) => project.role !== 'viewer')
}

async function load(): Promise<void> {
  error.value = ''
  try {
    const result = await listMyTasks({
      assignedToMe: mine.value,
      personal: scope.value === 'personal',
      projectId: typeof scope.value === 'number' ? scope.value : null,
      status: status.value,
      q: query.value,
      tag: tag.value,
    })
    const keepDone = showDone.value || status.value === 'done'
    tasks.value = keepDone ? result : result.filter((task) => task.status !== 'done')
  } catch {
    error.value = 'Could not load tasks. Is the backend running?'
  } finally {
    loaded.value = true
  }
}

watch(scope, async (value) => {
  tag.value = ''
  tags.value = []
  if (typeof value === 'number') {
    try {
      tags.value = await listTags(value)
    } catch {
      tags.value = []
    }
  }
  await load()
})

watch([status, tag, mine, showDone], () => {
  void load()
})

onMounted(async () => {
  try {
    projects.value = await listProjects()
  } catch {
    projects.value = []
  }
  await load()
})

function resetAddForm(): void {
  newTitle.value = ''
  newProject.value = null
  newPriority.value = 2
  newDue.value = ''
  newText.value = ''
}

async function submitAdd(): Promise<void> {
  const title = newTitle.value.trim()
  if (!title) return
  const payload = {
    title,
    description: newText.value.trim(),
    priority: newPriority.value,
    due_date: newDue.value || null,
  }
  try {
    if (newProject.value === null) {
      await createPersonalTask(payload)
    } else {
      await createTask(newProject.value, payload)
    }
  } catch {
    error.value = 'Could not add the task.'
    return
  }
  resetAddForm()
  adding.value = false
  await load()
}

function cancelAdd(): void {
  adding.value = false
  resetAddForm()
}

async function setStatus(task: MyTask, next: TaskStatus): Promise<void> {
  try {
    if (task.project_id === null) {
      await updatePersonalTask(task.id, { status: next })
    } else {
      await updateTask(task.project_id, task.id, { status: next })
    }
  } catch {
    error.value = 'Could not update the task.'
    return
  }
  await load()
}

function toggleDone(task: MyTask): void {
  void setStatus(task, task.status === 'done' ? 'backlog' : 'done')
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
  editProject.value = null
  editText.value = task.description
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
      await updatePersonalTask(task.id, {
        ...change,
        ...(editProject.value !== null ? { project_id: editProject.value } : {}),
      })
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
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Tasks</h1>
      <button
        v-if="!adding"
        type="button"
        class="button-primary task-new"
        @click="adding = true"
      >
        <span class="btn-icon" aria-hidden="true">+</span><span class="btn-label">New task</span>
      </button>
    </header>

    <p v-if="error" class="page-error" role="alert">{{ error }}</p>

    <section v-if="adding" class="panel task-editor">
      <form class="field-form task-add" @submit.prevent="submitAdd">
        <label class="field field-wide">
          <span>Title</span>
          <input v-model="newTitle" name="new-title" type="text" maxlength="200" required />
        </label>
        <label class="field">
          <span>Belongs to</span>
          <select v-model="newProject" name="new-project">
            <option :value="null">None (personal)</option>
            <option v-for="project in writableProjects()" :key="project.id" :value="project.id">
              {{ project.name }}
            </option>
          </select>
        </label>
        <label class="field">
          <span>Priority</span>
          <select v-model="newPriority" name="new-priority">
            <option v-for="value in priorities" :key="value" :value="value">
              {{ PRIORITY_NAMES[value] }}
            </option>
          </select>
        </label>
        <label class="field">
          <span>Due</span>
          <input v-model="newDue" name="new-due" type="date" />
        </label>
        <label class="field field-wide">
          <span>Description</span>
          <textarea v-model="newText" name="new-text" maxlength="5000"></textarea>
        </label>
        <div class="actions">
          <button
            type="submit"
            class="button-primary task-add-save"
            :disabled="!newTitle.trim()"
          >
            Add task
          </button>
          <button type="button" class="button-secondary task-add-cancel" @click="cancelAdd">
            Cancel
          </button>
        </div>
      </form>
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent="load">
        <label class="field field-wide">
          <span>Words</span>
          <input
            v-model="query"
            name="q"
            type="text"
            maxlength="200"
            placeholder="Title or description"
          />
        </label>
        <label class="field">
          <span>Where</span>
          <select v-model="scope" name="scope">
            <option value="">Everywhere</option>
            <option value="personal">Personal</option>
            <option v-for="project in projects" :key="project.id" :value="project.id">
              {{ project.name }}
            </option>
          </select>
        </label>
        <label class="field">
          <span>Status</span>
          <select v-model="status" name="status">
            <option value="">Any status</option>
            <option v-for="value in STATUSES" :key="value" :value="value">
              {{ STATUS_NAMES[value] }}
            </option>
          </select>
        </label>
        <label v-if="typeof scope === 'number' && tags.length > 0" class="field">
          <span>Tag</span>
          <select v-model="tag" name="tag">
            <option value="">Any tag</option>
            <option v-for="name in tags" :key="name" :value="name">{{ name }}</option>
          </select>
        </label>
        <label class="field search-mine">
          <input v-model="mine" name="mine" type="checkbox" />
          <span>Assigned to me</span>
        </label>
        <label class="field search-mine">
          <input v-model="showDone" name="show-done" type="checkbox" />
          <span>Show done</span>
        </label>
        <div class="actions">
          <button type="submit" class="button-primary">
            <span class="btn-icon" aria-hidden="true">🔍</span><span class="btn-label">Search</span>
          </button>
        </div>
      </form>
    </section>

    <section class="panel task-list">
      <p v-if="!loaded" class="muted">Loading…</p>
      <template v-else>
        <p class="muted task-count">{{ tasks.length === 1 ? '1 task' : `${tasks.length} tasks` }}</p>
        <p v-if="tasks.length === 0" class="empty">
          No tasks to show. Add one before there is a project.
        </p>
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
                <input v-model="editTitle" name="edit-title" type="text" maxlength="200" required />
              </label>
              <label class="field">
                <span>Status</span>
                <select v-model="editStatus" name="edit-status">
                  <option v-for="value in STATUSES" :key="value" :value="value">
                    {{ STATUS_NAMES[value] }}
                  </option>
                </select>
              </label>
              <label class="field">
                <span>Priority</span>
                <select v-model="editPriority" name="edit-priority">
                  <option v-for="value in priorities" :key="value" :value="value">
                    {{ PRIORITY_NAMES[value] }}
                  </option>
                </select>
              </label>
              <label class="field">
                <span>Due</span>
                <input v-model="editDue" name="edit-due" type="date" />
              </label>
              <label v-if="task.project_id === null" class="field">
                <span>Project</span>
                <select v-model="editProject" name="edit-project">
                  <option :value="null">None (personal)</option>
                  <option v-for="project in writableProjects()" :key="project.id" :value="project.id">
                    {{ project.name }}
                  </option>
                </select>
              </label>
              <label class="field field-wide">
                <span>Description</span>
                <textarea v-model="editText" name="edit-text" maxlength="5000"></textarea>
              </label>
              <div class="actions">
                <button type="submit" class="button-primary task-save">Save</button>
                <button type="button" class="button-secondary task-cancel" @click="editingId = null">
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