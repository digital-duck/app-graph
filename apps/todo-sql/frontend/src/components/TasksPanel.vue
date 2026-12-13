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
import { listMilestones } from '../milestonesApi'
import type { Milestone } from '../milestonesApi'
import { listMembers } from '../projectsApi'
import type { Member } from '../projectsApi'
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

const props = defineProps<{ projectId: number; readonly?: boolean; revision?: number }>()

const emit = defineEmits<{ (e: 'changed'): void }>()

const VIEW_KEY = 'pm.taskView'

function readStoredView(): TaskView {
  try {
    const stored = localStorage.getItem(VIEW_KEY)
    return stored === 'board' || stored === 'timeline' ? stored : 'list'
  } catch {
    return 'list'
  }
}

const tasks = ref<Task[]>([])
const members = ref<Member[]>([])
const milestones = ref<Milestone[]>([])
const loaded = ref(false)
const error = ref('')
const view = ref<TaskView>(readStoredView())
const openId = ref<number | null>(null)
const newTitle = ref('')

let loadCounter = 0

const openTask = computed(() => tasks.value.find((task) => task.id === openId.value) ?? null)
const remaining = computed(() => tasks.value.filter((task) => task.status !== 'done').length)
const titleBlank = computed(() => newTitle.value.trim() === '')

watch(view, (next) => {
  try {
    localStorage.setItem(VIEW_KEY, next)
  } catch {
    // storage may be unavailable; the view just won't persist
  }
})

function describe(message: string, failure: unknown): string {
  if (failure instanceof ApiError) {
    if (failure.status === 422) return `${message} Check the values, the assignee and the milestone.`
    if (failure.status === 409) return `${message} That would make a cycle.`
  }
  return message
}

function replaceTask(updated: Task) {
  tasks.value = tasks.value.map((task) => (task.id === updated.id ? updated : task))
}

async function load() {
  const current = ++loadCounter
  try {
    const [loadedTasks, loadedMembers, loadedMilestones] = await Promise.all([
      getTasks(props.projectId),
      listMembers(props.projectId),
      listMilestones(props.projectId),
    ])
    if (current !== loadCounter) return
    tasks.value = loadedTasks
    members.value = loadedMembers
    milestones.value = loadedMilestones
    error.value = ''
  } catch (failure) {
    if (current !== loadCounter) return
    error.value = describe('Could not load tasks. Is the backend running?', failure)
  } finally {
    if (current === loadCounter) loaded.value = true
  }
}

async function afterMutation() {
  try {
    milestones.value = await listMilestones(props.projectId)
  } catch (failure) {
    error.value = describe('Could not load milestones.', failure)
  }
  emit('changed')
}

async function addTask() {
  const title = newTitle.value.trim()
  if (props.readonly || title === '') return
  try {
    const created = await createTask(props.projectId, { title })
    tasks.value = [...tasks.value, created]
    newTitle.value = ''
    error.value = ''
  } catch (failure) {
    error.value = describe('Could not add the task.', failure)
    return
  }
  await afterMutation()
}

async function applyChange(id: number, change: Partial<TaskInput>): Promise<boolean> {
  try {
    const updated = await updateTask(props.projectId, id, change)
    replaceTask(updated)
    error.value = ''
  } catch (failure) {
    error.value = describe('Could not update the task.', failure)
    return false
  }
  if ('status' in change) {
    try {
      tasks.value = await getTasks(props.projectId)
    } catch (failure) {
      error.value = describe('Could not reload the tasks.', failure)
    }
  }
  await afterMutation()
  return true
}

function toggle(id: number) {
  const task = tasks.value.find((candidate) => candidate.id === id)
  if (!task) return
  const status: TaskStatus = task.status === 'done' ? 'backlog' : 'done'
  void applyChange(id, { status })
}

function move(id: number, status: TaskStatus) {
  void applyChange(id, { status })
}

async function save(id: number, change: Partial<TaskInput>) {
  if (Object.keys(change).length === 0) {
    openId.value = null
    return
  }
  if (await applyChange(id, change)) openId.value = null
}

async function remove(id: number) {
  try {
    await deleteTask(props.projectId, id)
    tasks.value = tasks.value.filter((task) => task.id !== id)
    if (openId.value === id) openId.value = null
    error.value = ''
  } catch (failure) {
    error.value = describe('Could not delete the task.', failure)
    return
  }
  await afterMutation()
}

async function link(id: number, dependsOnId: number) {
  try {
    replaceTask(await addDependency(props.projectId, id, dependsOnId))
    error.value = ''
  } catch (failure) {
    error.value = describe('Could not link the tasks.', failure)
  }
}

async function unlink(id: number, dependsOnId: number) {
  try {
    replaceTask(await removeDependency(props.projectId, id, dependsOnId))
    error.value = ''
  } catch (failure) {
    error.value = describe('Could not unlink the tasks.', failure)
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
          @click="view = 'list'"
        >
          List
        </button>
        <button
          type="button"
          class="button-secondary view-board"
          :aria-pressed="view === 'board'"
          @click="view = 'board'"
        >
          Board
        </button>
        <button
          type="button"
          class="button-secondary view-timeline"
          :aria-pressed="view === 'timeline'"
          @click="view = 'timeline'"
        >
          Timeline
        </button>
      </div>
    </header>

    <form v-if="!readonly" class="task-form" @submit.prevent="addTask">
      <label for="new-task" class="visually-hidden">New task</label>
      <input id="new-task" v-model="newTitle" type="text" name="title" placeholder="New task" />
      <button type="submit" class="button-primary" :disabled="titleBlank">Add</button>
    </form>

    <p v-if="error" class="task-error" role="alert">{{ error }}</p>
    <p v-if="!loaded" class="task-status">Loading…</p>
    <p v-else-if="tasks.length === 0 && !error" class="empty">No tasks yet.</p>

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

    <template v-if="loaded">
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