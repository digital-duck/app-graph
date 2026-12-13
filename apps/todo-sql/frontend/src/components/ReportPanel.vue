<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { getProjectReport } from '../reportsApi'
import type { ProjectReport } from '../reportsApi'
import { STATUS_NAMES, STATUSES } from '../tasksApi'
import BurndownChart from './BurndownChart.vue'

const props = defineProps<{ projectId: number; revision?: number }>()

const report = ref<ProjectReport | null>(null)
const loaded = ref(false)
const failed = ref(false)

let latestRequest = 0

async function load(): Promise<void> {
  const requestId = ++latestRequest
  try {
    const result = await getProjectReport(props.projectId)
    if (requestId !== latestRequest) return
    report.value = result
    failed.value = false
  } catch {
    if (requestId !== latestRequest) return
    failed.value = true
  } finally {
    if (requestId === latestRequest) loaded.value = true
  }
}

const untrackedText = computed(() => {
  const count = report.value?.untracked ?? 0
  return count === 1
    ? `${count} finished task from before finish times were recorded is left out.`
    : `${count} finished tasks from before finish times were recorded are left out.`
})

onMounted(load)
watch(() => props.revision, load)
</script>

<template>
  <section class="panel report-panel">
    <h2>Report</h2>
    <p v-if="failed" class="page-error" role="alert">Could not load the report.</p>
    <p v-else-if="!loaded" class="muted">Loading…</p>
    <template v-else-if="report">
      <p v-if="report.total === 0" class="empty">Nothing to report yet.</p>
      <template v-else>
        <div class="report-progress">
          <progress
            class="progress-bar"
            max="100"
            :value="report.percent_done"
            :aria-label="`${report.percent_done}% done`"
          ></progress>
          <span class="report-percent">{{ report.percent_done }}% done</span>
        </div>

        <ul class="report-counts">
          <li v-for="status in STATUSES" :key="status" class="report-count" :data-status="status">
            <strong>{{ report.by_status[status] }}</strong> {{ STATUS_NAMES[status] }}
          </li>
          <li class="report-count report-blocked"><strong>{{ report.blocked }}</strong> Blocked</li>
          <li
            class="report-count report-overdue-count"
            :class="{ overdue: report.overdue.length > 0 }"
          >
            <strong>{{ report.overdue.length }}</strong> Overdue
          </li>
        </ul>

        <h3 class="report-heading">Burndown</h3>
        <BurndownChart :points="report.burndown" />
        <p v-if="report.untracked > 0" class="muted report-untracked">{{ untrackedText }}</p>

        <template v-if="report.overdue.length > 0">
          <h3 class="report-heading">Overdue</h3>
          <ul class="rows report-overdue">
            <li v-for="task in report.overdue" :key="task.id" class="row">
              <div class="row-main">
                <span class="task-title">{{ task.title }}</span>
                <span class="muted"> · {{ task.assignee_email ?? 'unassigned' }}</span>
              </div>
              <span class="overdue">Overdue {{ task.due_date }}</span>
            </li>
          </ul>
        </template>

        <template v-if="report.workload.length > 0">
          <h3 class="report-heading">Workload</h3>
          <ul class="rows report-workload">
            <li
              v-for="(entry, index) in report.workload"
              :key="entry.assignee_id ?? `unassigned-${index}`"
              class="row"
            >
              <span class="row-main">{{ entry.email ?? 'Unassigned' }}</span>
              <span class="muted">{{ entry.open }} open · {{ entry.done }} done</span>
            </li>
          </ul>
        </template>

        <template v-if="report.milestones.length > 0">
          <h3 class="report-heading">Milestones</h3>
          <ul class="rows report-milestones">
            <li v-for="milestone in report.milestones" :key="milestone.id" class="row">
              <span class="row-main">{{ milestone.name }}<span v-if="milestone.due_date" class="muted"> · due {{ milestone.due_date }}</span></span>
              <span v-if="milestone.overdue" class="overdue">Overdue</span>
              <span class="muted">{{ milestone.done_count }} of {{ milestone.task_count }} done</span>
            </li>
          </ul>
        </template>
      </template>
    </template>
  </section>
</template>