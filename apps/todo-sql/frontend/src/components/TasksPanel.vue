<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { taskComments } from '../commentsApi'
import { taskContacts } from '../linksApi'
import { ApiError } from '../http'
import { listMilestones } from '../milestonesApi'
import type { Milestone } from '../milestonesApi'
import { listMembers } from '../projectsApi'
import type { Member } from '../projectsApi'
import { addDependency, createTask, deleteTask, getTasks, removeDependency, updateTask } from '../tasksApi'
import type { Task, TaskInput, TaskStatus } from '../tasksApi'
import CommentThread from './CommentThread.vue'
import ContactLinks from './ContactLinks.vue'
import TaskBoard from './TaskBoard.vue'
import TaskEditor from './TaskEditor.vue'
import TaskItem from './TaskItem.vue'
import TaskTimeline from './TaskTimeline.vue'

const props = defineProps<{
  projectId: number
  readonly?: boolean
  // changes whenever the project's members or milestones do: that can unassign tasks or clear their milestone
  revision?: number
}>()

const emit = defineEmits<{
  // a task was added, changed or deleted: milestone counts follow
  changed: []
}>()

const VIEW_KEY = 'pm.taskView'

const tasks = ref<Task[]>([])
const members = ref<Member[]>([])
const milestones = ref<Milestone[]>([])
const newTitle = ref<string>('')
type View = 'list' | 'board' | 'timeline'
const VIEWS: View[] = ['list', 'board', 'timeline']
const VIEW_NAMES: Record<View, string> = { list: 'List', board: 'Board', timeline: 'Timeline' }
const stored = localStorage.getItem(VIEW_KEY)
const view = ref<View>(VIEWS.find((v) => v === stored) ?? 'list')
const openId = ref<number | null>(null)
const loading = ref<boolean>(true)
const error = ref<string>('')

const remaining = computed(() => tasks.value.filter((t) => t.status !== 'done').length)
const open = computed(() => tasks.value.find((t) => t.id === openId.value) ?? null)

async function attempt(failure: string, action: () => Promise<void>): Promise<boolean> {
  try {
    await action()
    error.value = ''
    return true
  } catch (cause) {
    error.value =
      cause instanceof ApiError && cause.status === 422
        ? `${failure} Check the values, the assignee and the milestone.`
        : cause instanceof ApiError && cause.status === 409
          ? `${failure} That would make a cycle.`
          : failure
    return false
  }
}

async function load() {
  await attempt('Could not load tasks. Is the backend running?', async () => {
    const [loaded, people, planned] = await Promise.all([
      getTasks(props.projectId),
      listMembers(props.projectId),
      listMilestones(props.projectId),
    ])
    tasks.value = loaded
    members.value = people
    milestones.value = planned
  })
  loading.value = false
}

onMounted(load)
watch(() => props.revision, load)
watch(view, (value) => localStorage.setItem(VIEW_KEY, value))

// the counts on a milestone come from the tasks
async function refreshMilestones() {
  milestones.value = await listMilestones(props.projectId)
}

async function onSubmit() {
  const title = newTitle.value.trim()
  if (!title) return
  await attempt('Could not add the task.', async () => {
    const created = await createTask(props.projectId, { title })
    tasks.value = [...tasks.value, created]
    newTitle.value = ''
    await refreshMilestones()
    emit('changed')
  })
}

function change(id: number, fields: Partial<TaskInput>) {
  return attempt('Could not update the task.', async () => {
    const updated = await updateTask(props.projectId, id, fields)
    tasks.value = tasks.value.map((t) => (t.id === id ? updated : t))
    // finishing or reopening a task changes whether the tasks waiting for it are blocked
    if ('status' in fields) tasks.value = await getTasks(props.projectId)
    await refreshMilestones()
    emit('changed')
  })
}

function swap(updated: Task) {
  tasks.value = tasks.value.map((t) => (t.id === updated.id ? updated : t))
}

async function onLink(dependsOnId: number) {
  if (openId.value === null) return
  const id = openId.value
  await attempt('Could not add the dependency.', async () => swap(await addDependency(props.projectId, id, dependsOnId)))
}

async function onUnlink(dependsOnId: number) {
  if (openId.value === null) return
  const id = openId.value
  await attempt('Could not remove the dependency.', async () => swap(await removeDependency(props.projectId, id, dependsOnId)))
}

function onToggle(id: number) {
  const target = tasks.value.find((t) => t.id === id)
  if (target) void change(id, { status: target.status === 'done' ? 'backlog' : 'done' })
}

function onMove(id: number, status: TaskStatus) {
  void change(id, { status })
}

async function onSave(fields: Partial<TaskInput>) {
  if (openId.value === null) return
  if (Object.keys(fields).length === 0 || (await change(openId.value, fields))) openId.value = null
}

async function onDelete(id: number) {
  await attempt('Could not delete the task.', async () => {
    await deleteTask(props.projectId, id)
    tasks.value = tasks.value.filter((t) => t.id !== id)
    await refreshMilestones()
    emit('changed')
    if (openId.value === id) openId.value = null
  })
}
</script>

<template>
  <section class="panel tasks-panel">
    <header class="task-header">
      <h2>Tasks</h2>
      <span v-if="tasks.length > 0" class="task-count">{{ remaining }} of {{ tasks.length }} remaining</span>
      <div class="view-switch" role="group" aria-label="View">
        <button
          v-for="option in VIEWS"
          :key="option"
          type="button"
          class="button-secondary"
          :class="`view-${option}`"
          :aria-pressed="view === option"
          @click="view = option"
        >
          {{ VIEW_NAMES[option] }}
        </button>
      </div>
    </header>

    <form v-if="!readonly" class="task-form" @submit.prevent="onSubmit">
      <label for="new-task" class="visually-hidden">New task</label>
      <input id="new-task" v-model="newTitle" type="text" placeholder="What needs doing?" autocomplete="off" maxlength="200" />
      <button type="submit" class="button-primary" :disabled="!newTitle.trim()">Add</button>
    </form>

    <p v-if="error" class="task-error" role="alert">{{ error }}</p>

    <TaskEditor
      v-if="open"
      :key="open.id"
      :task="open"
      :members="members"
      :milestones="milestones"
      :tasks="tasks"
      :readonly="readonly"
      @save="onSave"
      @link="onLink"
      @unlink="onUnlink"
      @delete="onDelete(open.id)"
      @cancel="openId = null"
    />
    <ContactLinks v-if="open" :key="`contacts-${open.id}`" :path="taskContacts(projectId, open.id)" @changed="emit('changed')" />
    <CommentThread v-if="open" :key="`comments-${open.id}`" :path="taskComments(projectId, open.id)" @changed="emit('changed')" />

    <p v-if="loading" class="task-status">Loading…</p>
    <template v-else-if="tasks.length > 0">
      <TaskTimeline v-if="view === 'timeline'" :tasks="tasks" :milestones="milestones" @open="openId = $event" />
      <TaskBoard v-else-if="view === 'board'" :tasks="tasks" :readonly="readonly" @move="onMove" @open="openId = $event" />
      <ul v-else class="items">
        <TaskItem
          v-for="task in tasks"
          :key="task.id"
          :task="task"
          :readonly="readonly"
          @toggle="onToggle"
          @open="openId = $event"
          @delete="onDelete"
        />
      </ul>
    </template>
    <p v-else-if="!error" class="empty">No tasks yet.</p>
  </section>
</template>
