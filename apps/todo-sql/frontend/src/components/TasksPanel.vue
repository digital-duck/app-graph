<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import CommentThread from './CommentThread.vue'
import ContactLinks from './ContactLinks.vue'
import TaskItem from './TaskItem.vue'
import TaskBoard from './TaskBoard.vue'
import TaskEditor from './TaskEditor.vue'
import TaskTimeline from './TaskTimeline.vue'
import { taskComments } from '../commentsApi'
import { taskContacts } from '../linksApi'
import {
  addDependency,
  createTask,
  deleteTask,
  getTasks,
  removeDependency,
  updateTask,
  type Task,
  type TaskInput,
  type TaskStatus,
} from '../tasksApi'
import { listMembers, type Member } from '../projectsApi'
import { listMilestones, type Milestone } from '../milestonesApi'
import { ApiError } from '../http'

type TaskView = 'list' | 'board' | 'timeline'

const VIEW_KEY = 'pm.taskView'

const props = defineProps<{
  projectId: number
  readonly?: boolean
  revision?: number
}>()

const emit = defineEmits<{
  changed: []
}>()

function readView(): TaskView {
  const stored = localStorage.getItem(VIEW_KEY)
  return stored === 'board' || stored === 'timeline' ? stored : 'list'
}

const tasks = ref<Task[]>([])
const members = ref<Member[]>([])
const milestones = ref<Milestone[]>([])
const loaded = ref<boolean>(false)
const error = ref<string>('')
const view = ref<TaskView>(readView())
const newTitle = ref<string>('')
const openId = ref<number | null>(null)

const trimmedTitle = computed<string>(() => newTitle.value.trim())
const remaining = computed<number>(() => tasks.value.filter((task) => task.status !== 'done').length)
const open = computed<Task | null>(
  () => tasks.value.find((task) => task.id === openId.value) ?? null,
)

function describe(base: string, err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 422) return `${base} Check the values, the assignee and the milestone.`
    if (err.status === 409) return `${base} That would make a cycle.`
  }
  return base
}

function setView(next: TaskView): void {
  view.value = next
  localStorage.setItem(VIEW_KEY, next)
}

function replaceTask(updated: Task): void {
  tasks.value = tasks.value.map((task) => (task.id === updated.id ? updated : task))
}

async function load(): Promise<void> {
  try {
    const [loadedTasks, loadedMembers, loadedMilestones] = await Promise.all([
      getTasks(props.projectId),
      listMembers(props.projectId),
      listMilestones(props.projectId),
    ])
    tasks.value = loadedTasks
    members.value = loadedMembers
    milestones.value = loadedMilestones
    error.value = ''
  } catch (err) {
    error.value = describe('Could not load tasks. Is the backend running?', err)
  } finally {
    loaded.value = true
  }
}

async function reloadMilestones(): Promise<void> {
  milestones.value = await listMilestones(props.projectId)
}

async function applyUpdate(id: number, change: Partial<TaskInput>): Promise<boolean> {
  try {
    const updated = await updateTask(props.projectId, id, change)
    replaceTask(updated)
    if ('status' in change) tasks.value = await getTasks(props.projectId)
    await reloadMilestones()
    error.value = ''
    emit('changed')
    return true
  } catch (err) {
    error.value = describe('Could not update the task.', err)
    return false
  }
}

async function add(): Promise<void> {
  const title = trimmedTitle.value
  if (title === '') return
  try {
    const created = await createTask(props.projectId, { title })
    tasks.value = [...tasks.value, created]
    newTitle.value = ''
    await reloadMilestones()
    error.value = ''
    emit('changed')
  } catch (err) {
    error.value = describe('Could not add the task.', err)
  }
}

async function remove(id: number): Promise<void> {
  try {
    await deleteTask(props.projectId, id)
    tasks.value = tasks.value.filter((task) => task.id !== id)
    if (openId.value === id) openId.value = null
    await reloadMilestones()
    error.value = ''
    emit('changed')
  } catch (err) {
    error.value = describe('Could not delete the task.', err)
  }
}

async function toggle(id: number): Promise<void> {
  const task = tasks.value.find((candidate) => candidate.id === id)
  if (!task) return
  await applyUpdate(id, { status: task.status === 'done' ? 'backlog' : 'done' })
}

async function move(id: number, status: TaskStatus): Promise<void> {
  await applyUpdate(id, { status })
}

async function save(id: number, change: Partial<TaskInput>): Promise<void> {
  if (Object.keys(change).length === 0) {
    openId.value = null
    return
  }
  if (await applyUpdate(id, change)) openId.value = null
}

async function link(id: number, dependsOnId: number): Promise<void> {
  try {
    replaceTask(await addDependency(props.projectId, id, dependsOnId))
    error.value = ''
  } catch (err) {
    error.value = describe('Could not link the tasks.', err)
  }
}

async function unlink(id: number, dependsOnId: number): Promise<void> {
  try {
    replaceTask(await removeDependency(props.projectId, id, dependsOnId))
    error.value = ''
  } catch (err) {
    error.value = describe('Could not unlink the tasks.', err)
  }
}

onMounted(load)
watch(() => props.revision, load)
</script>

<template>
  <section class="panel tasks-panel">
    <header class="task-header">
      <h2>Tasks</h2>
      <span v-if="tasks.length > 0" class="task-count">{{ remaining }} of {{ tasks.length }} remaining</span>
      <div class="view-switch" role="group">
        <button
          type="button"
          class="button-secondary view-list"
          :aria-pressed="view === 'list'"
          @click="setView('list')"
        >List</button>
        <button
          type="button"
          class="button-secondary view-board"
          :aria-pressed="view === 'board'"
          @click="setView('board')"
        >Board</button>
        <button
          type="button"
          class="button-secondary view-timeline"
          :aria-pressed="view === 'timeline'"
          @click="setView('timeline')"
        >Timeline</button>
      </div>
    </header>

    <form v-if="!readonly" class="task-form" @submit.prevent="add">
      <label for="new-task" class="visually-hidden">New task</label>
      <input id="new-task" v-model="newTitle" type="text" placeholder="New task" />
      <button type="submit" class="button-primary" :disabled="trimmedTitle === ''">Add</button>
    </form>

    <p v-if="error" class="task-error" role="alert">{{ error }}</p>
    <p v-if="!loaded" class="task-status">Loading…</p>

    <template v-else>
      <p v-if="tasks.length === 0 && !error" class="empty">No tasks yet.</p>

      <template v-if="open">
        <TaskEditor
          :key="open.id"
          :task="open"
          :members="members"
          :milestones="milestones"
          :tasks="tasks"
          :readonly="readonly"
          @save="save(open.id, $event)"
          @delete="remove(open.id)"
          @cancel="openId = null"
          @link="link(open.id, $event)"
          @unlink="unlink(open.id, $event)"
        />
        <ContactLinks
          :key="`contacts-${open.id}`"
          :path="taskContacts(projectId, open.id)"
          @changed="emit('changed')"
        />
        <CommentThread
          :key="`comments-${open.id}`"
          :path="taskComments(projectId, open.id)"
          @changed="emit('changed')"
        />
      </template>

      <ul v-if="view === 'list'" class="items">
        <TaskItem
          v-for="task in tasks"
          :key="task.id"
          :task="task"
          :readonly="readonly"
          @toggle="toggle"
          @open="openId = $event"
          @delete="remove"
        />
      </ul>
      <TaskBoard
        v-else-if="view === 'board'"
        :tasks="tasks"
        :readonly="readonly"
        @move="move"
        @open="openId = $event"
      />
      <TaskTimeline
        v-else
        :tasks="tasks"
        :milestones="milestones"
        @open="openId = $event"
      />
    </template>
  </section>
</template>