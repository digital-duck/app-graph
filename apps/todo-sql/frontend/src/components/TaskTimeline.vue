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

function compareEntries(a: Entry, b: Entry): number {
  if (a.date !== b.date) {
    if (a.date === null) return 1
    if (b.date === null) return -1
    return a.date < b.date ? -1 : 1
  }
  if (a.kind !== b.kind) return a.kind === 'milestone' ? -1 : 1
  return a.id - b.id
}

const groups = computed<Group[]>(() => {
  const entries: Entry[] = [
    ...props.milestones.map(
      (milestone): Entry => ({ kind: 'milestone', id: milestone.id, date: milestone.due_date, milestone }),
    ),
    ...props.tasks
      .filter((task) => !(task.status === 'done' && task.due_date === null))
      .map((task): Entry => ({ kind: 'task', id: task.id, date: task.due_date, task })),
  ].sort(compareEntries)

  const byKey = new Map<string, Group>()
  for (const entry of entries) {
    const key = entry.date === null ? NO_DATE : entry.date.slice(0, 7)
    let group = byKey.get(key)
    if (!group) {
      group = { key, heading: key, entries: [] }
      byKey.set(key, group)
    }
    group.entries.push(entry)
  }
  return [...byKey.values()]
})

function milestoneOverdue(milestone: Milestone): boolean {
  return (
    milestone.due_date !== null &&
    milestone.due_date < today() &&
    milestone.done_count < milestone.task_count
  )
}

function blockedNote(task: Task): string {
  const titles = task.depends_on
    .map((id) => props.tasks.find((candidate) => candidate.id === id))
    .filter((dependency): dependency is Task => dependency !== undefined && dependency.status !== 'done')
    .map((dependency) => dependency.title)
  return titles.length > 0 ? `Blocked by ${titles.join(', ')}` : ''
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
            <span class="muted timeline-note">
              {{ entry.milestone.done_count }} of {{ entry.milestone.task_count }} done
            </span>
          </template>
          <template v-else>
            <button type="button" class="task-open" @click="emit('open', entry.task.id)">
              <span class="task-title">{{ entry.task.title }}</span>
            </button>
            <span v-if="isOverdue(entry.task)" class="overdue">Overdue</span>
            <span v-if="blockedNote(entry.task)" class="muted timeline-note">{{ blockedNote(entry.task) }}</span>
          </template>
        </li>
      </ul>
    </section>
    <p v-if="groups.length === 0" class="empty">Nothing to show yet.</p>
  </div>
</template>