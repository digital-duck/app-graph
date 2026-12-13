<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import CommentThread from './CommentThread.vue'
import ContactLinks from './ContactLinks.vue'
import TaskBoard from './TaskBoard.vue'
import TaskEditor from './TaskEditor.vue'
import TaskItem from './TaskItem.vue'
import TaskTimeline from './TaskTimeline.vue'
import { taskComments } from '../commentsApi'
import { taskContacts } from '../linksApi'
import { ApiError } from '../http'
import { listMembers } from '../projectsApi'
import type { Member } from '../projectsApi'
import { listMilestones } from '../milestonesApi'
import type { Milestone } from '../milestonesApi'
import {
  addDependency,
  createTask,
  deleteTask,
  getTasks,
  removeDependency,
  updateTask,
} from '../tasksApi'
import type { Task, TaskInput, TaskStatus } from '../tasksApi'

type TaskView = 'list' | 'board' | 'timeline'

const VIEW_KEY = 'pm.taskView'

const props = defineProps<{ projectId: number; readonly?: boolean; revision?: number }>()

const emit = defineEmits<{ changed: [] }>()

function readStoredView(): TaskView {
  const stored = localStorage.getItem(VIEW_KEY)
  return stored === 'board' || stored === 'timeline' ? stored : 'list'
}

const tasks = ref<Task[]>([])
const members = ref<Member[]>([])
const milestones = ref<Milestone[]>([])
const view = ref<TaskView>(readStoredView())
const title = ref('')
const openId = ref<number | null>(null)
const error = ref('')
const loaded = ref(false)

let latestLoad = 0

const trimmedTitle = computed(() => title.value.trim())
const remaining = computed(() => tasks.value.filter((task) => task.status !== 'done').length)
const openTask = computed<Task | null>(
  () => tasks.value.find((task) => task.id === openId.value) ?? null,
)

function failure(base: string, cause: unknown): string {
  let message = base
  if (cause instanceof ApiError) {
    if (cause.status === 422) message += ' Check the values, the assignee and the milestone.'
    if (cause.status === 409) message += ' That would make a cycle.'
  }
  return message
}

function setView(next: TaskView) {
  view.value = next
  localStorage.setItem(VIEW_KEY, next)
}

async function load() {
  const ticket = ++latestLoad
  try {
    const [loadedTasks, loadedMembers, loadedMilestones] = await Promise.all([
      getTasks(props.projectId),
      listMembers(props.projectId),
      listMilestones(props.projectId),
    ])
    if (ticket !== latestLoad) return
    tasks.value = loadedTasks
    members.value = loadedMembers
    milestones.value = loadedMilestones
    error.value = ''
  } catch (cause) {
    if (ticket !== latestLoad) return
    error.value = failure('Could not load tasks. Is the backend running?', cause)
  } finally {
    if (ticket === latestLoad) loaded.value = true
  }
}

function replaceTask(updated: Task) {
  tasks.value = tasks.value.map((task) => (task.id === updated.id ? updated : task))
}

async function refreshMilestones() {
  milestones.value = await listMilestones(props.projectId)
}

async function submitNew() {
  const text = trimmedTitle.value
  if (props.readonly || !text) return
  try {
    const created = await createTask(props.projectId, { title: text })
    tasks.value = [...tasks.value, created]
    title.value = ''
    error.value = ''
    await refreshMilestones()
    emit('changed')
  } catch (cause) {
    error.value = failure('Could not add the task.', cause)
  }
}

async function applyUpdate(id: number, change: Partial<TaskInput>): Promise<boolean> {
  try {
    const updated = await updateTask(props.projectId, id, change)
    replaceTask(updated)
    if ('status' in change) tasks.value = await getTasks(props.projectId)
    error.value = ''
    await refreshMilestones()
    emit('changed')
    return true
  } catch (cause) {
    error.value = failure('Could not update the task.', cause)
    return false
  }
}

async function remove(id: number) {
  try {
    await deleteTask(props.projectId, id)
    tasks.value = tasks.value.filter((task) => task.id !== id)
    if (openId.value === id) openId.value = null
    error.value = ''
    await refreshMilestones()
    emit('changed')
  } catch (cause) {
    error.value = failure('Could not delete the task.', cause)
  }
}

function toggle(id: number) {
  const task = tasks.value.find((candidate) => candidate.id === id)
  if (!task) return
  void applyUpdate(id, { status: task.status === 'done' ? 'backlog' : 'done' })
}

function move(id: number, status: TaskStatus) {
  void applyUpdate(id, { status })
}

async function save(id: number, change: Partial<TaskInput>) {
  if (Object.keys(change).length === 0) {
    openId.value = null
    return
  }
  if (await applyUpdate(id, change)) openId.value = null
}

async function link(id: number, dependsOnId: number) {
  try {
    replaceTask(await addDependency(props.projectId, id, dependsOnId))
    error.value = ''
  } catch (cause) {
    error.value = failure('Could not add the dependency.', cause)
  }
}

async function unlink(id: number, dependsOnId: number) {
  try {
    replaceTask(await removeDependency(props.projectId, id, dependsOnId))
    error.value = ''
  } catch (cause) {
    error.value = failure('Could not remove the dependency.', cause)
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

    <form v-if="!readonly" class="task-form" @submit.prevent="submitNew">
      <label class="visually-hidden" for="new-task">New task</label>
      <input id="new-task" v-model="title" type="text" name="title" placeholder="New task" />
      <button type="submit" class="button-primary" :disabled="!trimmedTitle">Add</button>
    </form>

    <p v-if="error" class="task-error" role="alert">{{ error }}</p>

    <template v-if="openTask">
      <TaskEditor
        :key="openTask.id"
        :task="openTask"
        :members="members"
        :milestones="milestones"
        :tasks="tasks"
        :readonly="readonly"
        @save="save(openTask.id, $event)"
        @delete="remove(openTask.id)"
        @cancel="openId = null"
        @link="link(openTask.id, $event)"
        @unlink="unlink(openTask.id, $event)"
      />
      <ContactLinks
        :key="`contacts-${openTask.id}`"
        :path="taskContacts(projectId, openTask.id)"
        @changed="emit('changed')"
      />
      <CommentThread
        :key="`comments-${openTask.id}`"
        :path="taskComments(projectId, openTask.id)"
        @changed="emit('changed')"
      />
    </template>

    <p v-if="!loaded" class="task-status">Loading…</p>
    <p v-else-if="tasks.length === 0 && !error" class="empty">No tasks yet.</p>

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
  </section>
</template>