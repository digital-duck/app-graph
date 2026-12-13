<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { Member } from '../projectsApi'
import type { Milestone } from '../milestonesApi'
import { PRIORITY_NAMES, STATUSES, STATUS_NAMES } from '../tasksApi'
import type { Task, TaskInput, TaskStatus } from '../tasksApi'

const props = defineProps<{
  task: Task
  members: Member[]
  milestones: Milestone[]
  tasks: Task[]
  readonly?: boolean
}>()

const emit = defineEmits<{
  save: [change: Partial<TaskInput>]
  delete: []
  cancel: []
  link: [dependsOnId: number]
  unlink: [dependsOnId: number]
}>()

const priorities = [1, 2, 3]

const title = ref<string>(props.task.title)
const description = ref<string>(props.task.description)
const status = ref<TaskStatus>(props.task.status)
const priority = ref<number>(props.task.priority)
const assigneeId = ref<number | null>(props.task.assignee_id)
const milestoneId = ref<number | null>(props.task.milestone_id)
const tagsText = ref<string>(props.task.tags.join(', '))
const dueDate = ref<string>(props.task.due_date ?? '')
const chosenDependency = ref<number | null>(null)

// Parent re-sends the same task after link/unlink; only a different task should discard edits.
watch(
  () => props.task.id,
  () => {
    title.value = props.task.title
    description.value = props.task.description
    status.value = props.task.status
    priority.value = props.task.priority
    assigneeId.value = props.task.assignee_id
    milestoneId.value = props.task.milestone_id
    tagsText.value = props.task.tags.join(', ')
    dueDate.value = props.task.due_date ?? ''
    chosenDependency.value = null
  },
)

const assigneeOptions = computed(() =>
  props.members.filter(
    (member) => member.role !== 'viewer' || member.user_id === props.task.assignee_id,
  ),
)

const dependencyCandidates = computed(() =>
  props.tasks.filter(
    (other) => other.id !== props.task.id && !props.task.depends_on.includes(other.id),
  ),
)

const titleBlank = computed(() => title.value.trim() === '')

function titleOf(id: number): string {
  return props.tasks.find((other) => other.id === id)?.title ?? `#${id}`
}

function submit() {
  if (props.readonly || titleBlank.value) return
  const change: Partial<TaskInput> = {}
  function consider<K extends keyof TaskInput>(key: K, value: TaskInput[K]) {
    if (JSON.stringify(value) !== JSON.stringify(props.task[key])) change[key] = value
  }
  consider('title', title.value.trim())
  consider('description', description.value.trim())
  consider('status', status.value)
  consider('priority', priority.value)
  consider('assignee_id', assigneeId.value)
  consider('milestone_id', milestoneId.value)
  consider(
    'tags',
    tagsText.value
      .split(',')
      .map((tag) => tag.trim())
      .filter((tag) => tag !== ''),
  )
  consider('due_date', dueDate.value === '' ? null : dueDate.value)
  emit('save', change)
}

function addDependency() {
  if (chosenDependency.value === null) return
  emit('link', chosenDependency.value)
  chosenDependency.value = null
}
</script>

<template>
  <form class="field-form task-editor" @submit.prevent="submit">
    <fieldset class="editor-fields" :disabled="readonly">
      <label class="field field-wide">
        Title
        <input v-model="title" type="text" name="title" />
      </label>
      <label class="field field-wide">
        Description
        <textarea v-model="description" name="description" rows="3"></textarea>
      </label>
      <label class="field">
        Status
        <select v-model="status" name="status">
          <option v-for="value in STATUSES" :key="value" :value="value">
            {{ STATUS_NAMES[value] }}
          </option>
        </select>
      </label>
      <label class="field">
        Priority
        <select v-model="priority" name="priority">
          <option v-for="value in priorities" :key="value" :value="value">
            {{ PRIORITY_NAMES[value] }}
          </option>
        </select>
      </label>
      <label class="field">
        Assignee
        <select v-model="assigneeId" name="assignee">
          <option :value="null">Unassigned</option>
          <option v-for="member in assigneeOptions" :key="member.user_id" :value="member.user_id">
            {{ member.email }}
          </option>
        </select>
      </label>
      <label class="field">
        Milestone
        <select v-model="milestoneId" name="milestone">
          <option :value="null">None</option>
          <option v-for="milestone in milestones" :key="milestone.id" :value="milestone.id">
            {{ milestone.name }}
          </option>
        </select>
      </label>
      <label class="field field-wide">
        Tags
        <input v-model="tagsText" type="text" name="tags" placeholder="comma separated" />
      </label>
      <label class="field">
        Due date
        <input v-model="dueDate" type="date" name="due_date" />
      </label>
    </fieldset>

    <div class="task-dependencies">
      <h3 class="editor-heading">Waits for</h3>
      <p v-if="task.depends_on.length === 0" class="muted">Nothing.</p>
      <ul v-else class="dependency-list">
        <li v-for="id in task.depends_on" :key="id" class="dependency">
          <span class="task-title">{{ titleOf(id) }}</span>
          <button
            v-if="!readonly"
            type="button"
            class="button-ghost dependency-remove"
            :aria-label="`Stop waiting for ${titleOf(id)}`"
            @click="emit('unlink', id)"
          >
            Remove
          </button>
        </li>
      </ul>
      <div v-if="!readonly && dependencyCandidates.length > 0" class="inline-form">
        <select v-model="chosenDependency" name="dependency" aria-label="Wait for another task">
          <option :value="null">Choose a task</option>
          <option v-for="candidate in dependencyCandidates" :key="candidate.id" :value="candidate.id">
            {{ candidate.title }}
          </option>
        </select>
        <button
          type="button"
          class="button-secondary dependency-add"
          :disabled="chosenDependency === null"
          @click="addDependency"
        >
          Add
        </button>
      </div>
    </div>

    <div class="actions">
      <button v-if="!readonly" type="submit" class="button-primary" :disabled="titleBlank">
        Save task
      </button>
      <button type="button" class="button-secondary editor-close" @click="emit('cancel')">
        Close
      </button>
      <button
        v-if="!readonly"
        type="button"
        class="button-ghost editor-delete"
        @click="emit('delete')"
      >
        Delete task
      </button>
    </div>
  </form>
</template>