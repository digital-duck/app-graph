<script setup lang="ts">
import { computed } from 'vue'
import { isOverdue, today } from '../dates'
import type { Milestone } from '../milestonesApi'
import type { Task } from '../tasksApi'

type Entry =
  | { kind: 'milestone'; key: string; id: number; date: string; milestone: Milestone }
  | { kind: 'task'; key: string; id: number; date: string; task: Task }

interface Group {
  label: string
  entries: Entry[]
}

const props = defineProps<{
  tasks: Task[]
  milestones: Milestone[]
}>()

const emit = defineEmits<{
  open: [id: number]
}>()

const NO_DATE = 'No date'

const entries = computed<Entry[]>(() => {
  const milestoneEntries = props.milestones.map<Entry>((milestone) => ({
    kind: 'milestone',
    key: `milestone-${milestone.id}`,
    id: milestone.id,
    date: milestone.due_date ?? '',
    milestone,
  }))
  const taskEntries = props.tasks
    .filter((task) => !(task.status === 'done' && task.due_date === null))
    .map<Entry>((task) => ({
      kind: 'task',
      key: `task-${task.id}`,
      id: task.id,
      date: task.due_date ?? '',
      task,
    }))
  return [...milestoneEntries, ...taskEntries]
})

function compareEntries(a: Entry, b: Entry): number {
  if (a.date !== b.date) return a.date < b.date ? -1 : 1
  if (a.kind !== b.kind) return a.kind === 'milestone' ? -1 : 1
  return a.id - b.id
}

const groups = computed<Group[]>(() => {
  const byMonth = new Map<string, Entry[]>()
  for (const entry of entries.value) {
    const label = entry.date ? entry.date.slice(0, 7) : NO_DATE
    const bucket = byMonth.get(label)
    if (bucket) bucket.push(entry)
    else byMonth.set(label, [entry])
  }
  return [...byMonth.entries()]
    .map(([label, items]) => ({ label, entries: [...items].sort(compareEntries) }))
    .sort((a, b) => {
      if (a.label === NO_DATE) return 1
      if (b.label === NO_DATE) return -1
      return a.label < b.label ? -1 : a.label > b.label ? 1 : 0
    })
})

const todayDate = computed(() => today())

function milestoneOverdue(milestone: Milestone): boolean {
  return (
    milestone.due_date !== null &&
    milestone.due_date < todayDate.value &&
    milestone.done_count < milestone.task_count
  )
}

function blockedNote(task: Task): string {
  if (!task.blocked) return ''
  const titles = task.depends_on
    .map((id) => props.tasks.find((candidate) => candidate.id === id))
    .filter((dependency): dependency is Task => dependency !== undefined && dependency.status !== 'done')
    .map((dependency) => dependency.title)
  return titles.length ? `Blocked by ${titles.join(', ')}` : ''
}
</script>

<template>
  <div class="timeline">
    <section v-for="group in groups" :key="group.label" class="timeline-group">
      <h3 class="timeline-month">{{ group.label }}</h3>
      <ul class="timeline-items">
        <li
          v-for="entry in group.entries"
          :key="entry.key"
          :class="['timeline-item', entry.kind === 'milestone' ? 'timeline-milestone' : 'timeline-task']"
        >
          <span class="timeline-date">{{ entry.date }}</span>
          <template v-if="entry.kind === 'task'">
            <button type="button" class="task-open" @click="emit('open', entry.task.id)">
              <span class="task-title">{{ entry.task.title }}</span>
            </button>
            <span v-if="isOverdue(entry.task)" class="overdue">Overdue</span>
            <span v-if="blockedNote(entry.task)" class="muted timeline-note">{{ blockedNote(entry.task) }}</span>
          </template>
          <template v-else>
            <strong class="task-title">{{ entry.milestone.name }}</strong>
            <span class="badge">Milestone</span>
            <span v-if="milestoneOverdue(entry.milestone)" class="overdue">Overdue</span>
            <span class="muted timeline-note">
              {{ entry.milestone.done_count }} of {{ entry.milestone.task_count }} done
            </span>
          </template>
        </li>
      </ul>
    </section>
    <p v-if="!groups.length" class="empty">Nothing to show yet.</p>
  </div>
</template>