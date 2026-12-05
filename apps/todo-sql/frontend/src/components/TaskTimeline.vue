<script setup lang="ts">
import { computed } from 'vue'
import { isOverdue, today as todayLocal } from '../dates'
import type { Milestone } from '../milestonesApi'
import type { Task } from '../tasksApi'

const props = defineProps<{
  tasks: Task[]
  milestones: Milestone[]
}>()

const emit = defineEmits<{
  open: [id: number]
}>()

interface Entry {
  key: string
  kind: 'milestone' | 'task'
  id: number
  title: string
  date: string | null
  note: string
  overdue: boolean
}

const titleOf = (id: number) => props.tasks.find((t) => t.id === id)?.title ?? `#${id}`

const entries = computed<Entry[]>(() => {
  const today = todayLocal()
  const fromMilestones = props.milestones.map<Entry>((m) => ({
    key: `m${m.id}`,
    kind: 'milestone',
    id: m.id,
    title: m.name,
    date: m.due_date,
    note: `${m.done_count} of ${m.task_count} done`,
    overdue: m.due_date !== null && m.due_date < today && m.done_count < m.task_count,
  }))
  // a finished task without a date has nothing to place on a timeline
  const shown = props.tasks.filter((t) => t.due_date !== null || t.status !== 'done')
  const fromTasks = shown.map<Entry>((t) => ({
    key: `t${t.id}`,
    kind: 'task',
    id: t.id,
    title: t.title,
    date: t.due_date,
    note: t.blocked
      ? `Blocked by ${t.depends_on.filter((d) => props.tasks.find((o) => o.id === d)?.status !== 'done').map(titleOf).join(', ')}`
      : '',
    overdue: isOverdue(t),
  }))
  return [...fromMilestones, ...fromTasks]
})

// by month, oldest first; entries without a date last. A milestone comes before the tasks of its day.
const groups = computed(() => {
  const byMonth = new Map<string, Entry[]>()
  for (const entry of entries.value) {
    const month = entry.date ? entry.date.slice(0, 7) : ''
    byMonth.set(month, [...(byMonth.get(month) ?? []), entry])
  }
  return [...byMonth.entries()]
    .sort(([a], [b]) => (a === '' ? 1 : b === '' ? -1 : a.localeCompare(b)))
    .map(([month, items]) => ({
      month,
      label: month === '' ? 'No date' : month,
      items: items.sort(
        (a, b) => (a.date ?? '').localeCompare(b.date ?? '') || (a.kind === b.kind ? a.id - b.id : a.kind === 'milestone' ? -1 : 1),
      ),
    }))
})
</script>

<template>
  <div class="timeline">
    <p v-if="entries.length === 0" class="empty">Nothing to show yet.</p>
    <section v-for="group in groups" :key="group.month" class="timeline-group">
      <h3 class="timeline-month">{{ group.label }}</h3>
      <ul class="timeline-items">
        <li v-for="entry in group.items" :key="entry.key" class="timeline-item" :class="`timeline-${entry.kind}`">
          <span class="timeline-date">{{ entry.date ?? '' }}</span>
          <button v-if="entry.kind === 'task'" type="button" class="task-open" @click="emit('open', entry.id)">
            <span class="task-title">{{ entry.title }}</span>
          </button>
          <strong v-else class="task-title">{{ entry.title }}</strong>
          <span v-if="entry.kind === 'milestone'" class="badge">Milestone</span>
          <span v-if="entry.overdue" class="overdue">Overdue</span>
          <span v-if="entry.note" class="muted timeline-note">{{ entry.note }}</span>
        </li>
      </ul>
    </section>
  </div>
</template>
