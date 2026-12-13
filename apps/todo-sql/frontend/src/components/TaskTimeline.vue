<script setup lang="ts">
import { computed } from 'vue'
import { isOverdue, today } from '../dates'
import type { Milestone } from '../milestonesApi'
import type { Task } from '../tasksApi'

type Entry =
  | { kind: 'milestone'; id: number; date: string | null; milestone: Milestone }
  | { kind: 'task'; id: number; date: string | null; task: Task }

interface Group {
  key: string
  heading: string
  entries: Entry[]
}

const props = defineProps<{
  tasks: Task[]
  milestones: Milestone[]
}>()

const emit = defineEmits<{
  (e: 'open', id: number): void
}>()

const NO_DATE = 'No date'

const titleById = computed(() => {
  const map = new Map<number, Task>()
  for (const task of props.tasks) map.set(task.id, task)
  return map
})

function compareEntries(a: Entry, b: Entry): number {
  const dateA = a.date ?? ''
  const dateB = b.date ?? ''
  if (dateA !== dateB) return dateA < dateB ? -1 : 1
  if (a.kind !== b.kind) return a.kind === 'milestone' ? -1 : 1
  return a.id - b.id
}

const groups = computed<Group[]>(() => {
  const entries: Entry[] = []
  for (const milestone of props.milestones) {
    entries.push({ kind: 'milestone', id: milestone.id, date: milestone.due_date, milestone })
  }
  for (const task of props.tasks) {
    if (task.status === 'done' && task.due_date === null) continue
    entries.push({ kind: 'task', id: task.id, date: task.due_date, task })
  }
  entries.sort(compareEntries)

  const buckets = new Map<string, Entry[]>()
  for (const entry of entries) {
    const key = entry.date ? entry.date.slice(0, 7) : NO_DATE
    const bucket = buckets.get(key)
    if (bucket) bucket.push(entry)
    else buckets.set(key, [entry])
  }

  const dated = [...buckets.keys()].filter((key) => key !== NO_DATE).sort()
  const keys = buckets.has(NO_DATE) ? [...dated, NO_DATE] : dated
  return keys.map((key) => ({
    key,
    heading: key,
    entries: buckets.get(key) ?? [],
  }))
})

function milestoneOverdue(milestone: Milestone): boolean {
  return (
    milestone.due_date !== null &&
    milestone.due_date < today() &&
    milestone.done_count < milestone.task_count
  )
}

function blockedNote(task: Task): string {
  if (!task.blocked) return ''
  const titles = task.depends_on
    .map((id) => titleById.value.get(id))
    .filter((dependency): dependency is Task => dependency !== undefined && dependency.status !== 'done')
    .map((dependency) => dependency.title)
  return titles.length > 0 ? `Blocked by ${titles.join(', ')}` : ''
}

function noteFor(entry: Entry): string {
  if (entry.kind === 'milestone') {
    return `${entry.milestone.done_count} of ${entry.milestone.task_count} done`
  }
  return blockedNote(entry.task)
}
</script>

<template>
  <div class="timeline">
    <section v-for="group in groups" :key="group.key" class="timeline-group">
      <h3 class="timeline-month">{{ group.heading }}</h3>
      <ul class="timeline-items">
        <li
          v-for="entry in group.entries"
          :key="`${entry.kind}-${entry.id}`"
          :class="['timeline-item', entry.kind === 'milestone' ? 'timeline-milestone' : 'timeline-task']"
        >
          <span class="timeline-date">{{ entry.date ?? '' }}</span>
          <template v-if="entry.kind === 'milestone'">
            <strong class="task-title">{{ entry.milestone.name }}</strong>
            <span class="badge">Milestone</span>
            <span v-if="milestoneOverdue(entry.milestone)" class="overdue">Overdue</span>
          </template>
          <template v-else>
            <button type="button" class="task-open" @click="emit('open', entry.task.id)">
              <span class="task-title">{{ entry.task.title }}</span>
            </button>
            <span v-if="isOverdue(entry.task)" class="overdue">Overdue</span>
          </template>
          <span v-if="noteFor(entry)" class="muted timeline-note">{{ noteFor(entry) }}</span>
        </li>
      </ul>
    </section>
    <p v-if="groups.length === 0" class="empty">Nothing to show yet.</p>
  </div>
</template>