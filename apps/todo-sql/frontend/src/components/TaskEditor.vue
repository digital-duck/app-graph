<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import type { Milestone } from '../milestonesApi'
import type { Member } from '../projectsApi'
import { PRIORITY_NAMES, STATUS_NAMES, STATUSES } from '../tasksApi'
import type { Task, TaskInput } from '../tasksApi'

const props = defineProps<{
  task: Task
  members: Member[]
  milestones: Milestone[]
  tasks: Task[] // the project's tasks: what this one may wait for
  readonly?: boolean
}>()

const emit = defineEmits<{
  save: [change: Partial<TaskInput>]
  delete: []
  cancel: []
  link: [dependsOnId: number]
  unlink: [dependsOnId: number]
}>()

const form = reactive({
  title: props.task.title,
  description: props.task.description,
  status: props.task.status,
  priority: props.task.priority,
  assignee_id: props.task.assignee_id,
  due_date: props.task.due_date ?? '',
  milestone_id: props.task.milestone_id,
  tags: props.task.tags.join(', '),
})
const picked = ref<number | null>(null)

const titleOf = (id: number) => props.tasks.find((t) => t.id === id)?.title ?? `#${id}`
const candidates = computed(() =>
  props.tasks.filter((t) => t.id !== props.task.id && !props.task.depends_on.includes(t.id)),
)

function onLink() {
  if (picked.value === null) return
  emit('link', picked.value)
  picked.value = null
}

// viewers cannot work on tasks; whoever already holds this one stays listed
const assignable = computed(() => props.members.filter((m) => m.role !== 'viewer' || m.user_id === props.task.assignee_id))

function onSubmit() {
  if (props.readonly || !form.title.trim()) return
  const next: TaskInput = {
    title: form.title.trim(),
    description: form.description.trim(),
    status: form.status,
    priority: form.priority,
    assignee_id: form.assignee_id,
    due_date: form.due_date || null,
    milestone_id: form.milestone_id,
    tags: form.tags.split(',').map((t) => t.trim()).filter((t) => t !== ''),
  }
  // only what changed, so that an edit does not undo someone else's
  const change = Object.fromEntries(Object.entries(next).filter(([key, value]) => JSON.stringify(value) !== JSON.stringify(props.task[key as keyof TaskInput])))
  emit('save', change)
}
</script>

<template>
  <form class="field-form task-editor" :aria-label="`Task ${task.title}`" @submit.prevent="onSubmit">
    <fieldset class="editor-fields" :disabled="readonly">
      <label class="field field-wide">
        Title
        <input v-model="form.title" name="title" type="text" maxlength="200" autocomplete="off" required />
      </label>
      <label class="field field-wide">
        Description
        <textarea v-model="form.description" name="description" rows="3" maxlength="5000" />
      </label>
      <label class="field">
        Status
        <select v-model="form.status" name="status">
          <option v-for="s in STATUSES" :key="s" :value="s">{{ STATUS_NAMES[s] }}</option>
        </select>
      </label>
      <label class="field">
        Priority
        <select v-model="form.priority" name="priority">
          <option v-for="n in [1, 2, 3]" :key="n" :value="n">{{ PRIORITY_NAMES[n] }}</option>
        </select>
      </label>
      <label class="field">
        Assignee
        <select v-model="form.assignee_id" name="assignee">
          <option :value="null">Unassigned</option>
          <option v-for="m in assignable" :key="m.user_id" :value="m.user_id">{{ m.email }}</option>
        </select>
      </label>
      <label class="field">
        Milestone
        <select v-model="form.milestone_id" name="milestone">
          <option :value="null">None</option>
          <option v-for="m in milestones" :key="m.id" :value="m.id">{{ m.name }}</option>
        </select>
      </label>
      <label class="field field-wide">
        Tags
        <input v-model="form.tags" name="tags" type="text" placeholder="comma separated" autocomplete="off" />
      </label>
      <label class="field">
        Due date
        <input v-model="form.due_date" name="due_date" type="date" />
      </label>
    </fieldset>
    <div class="task-dependencies">
      <h3 class="editor-heading">Waits for</h3>
      <p v-if="task.depends_on.length === 0" class="muted">Nothing.</p>
      <ul v-else class="dependency-list">
        <li v-for="id in task.depends_on" :key="id" class="dependency">
          <span class="task-title">{{ titleOf(id) }}</span>
          <button v-if="!readonly" type="button" class="button-ghost dependency-remove" :aria-label="`Stop waiting for ${titleOf(id)}`" @click="emit('unlink', id)">
            Remove
          </button>
        </li>
      </ul>
      <div v-if="!readonly && candidates.length > 0" class="inline-form">
        <select v-model="picked" name="dependency" aria-label="Wait for another task">
          <option :value="null">Choose a task</option>
          <option v-for="t in candidates" :key="t.id" :value="t.id">{{ t.title }}</option>
        </select>
        <button type="button" class="button-secondary dependency-add" :disabled="picked === null" @click="onLink">Add</button>
      </div>
    </div>
    <div class="actions">
      <button v-if="!readonly" type="submit" class="button-primary" :disabled="!form.title.trim()">Save task</button>
      <button type="button" class="button-secondary editor-close" @click="emit('cancel')">Close</button>
      <button v-if="!readonly" type="button" class="button-ghost editor-delete" @click="emit('delete')">Delete task</button>
    </div>
  </form>
</template>
