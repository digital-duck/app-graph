<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { getProjectReport } from '../reportsApi'
import type { ProjectReport } from '../reportsApi'
import { STATUS_NAMES, STATUSES } from '../tasksApi'
import BurndownChart from './BurndownChart.vue'

const props = defineProps<{
  projectId: number
  // changes whenever the project's tasks do
  revision?: number
}>()

const report = ref<ProjectReport | null>(null)
const loading = ref<boolean>(true)
const error = ref<string>('')

async function load() {
  try {
    report.value = await getProjectReport(props.projectId)
    error.value = ''
  } catch {
    error.value = 'Could not load the report.'
  }
  loading.value = false
}

onMounted(load)
watch(() => props.revision, load)
</script>

<template>
  <section class="panel report-panel">
    <h2>Report</h2>
    <p v-if="error" class="page-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <p v-else-if="report && report.total === 0" class="empty">Nothing to report yet.</p>
    <template v-else-if="report">
      <div class="report-progress">
        <progress class="progress-bar" max="100" :value="report.percent_done" :aria-label="`${report.percent_done}% done`" />
        <span class="report-percent">{{ report.percent_done }}% done</span>
      </div>
      <ul class="report-counts">
        <li v-for="s in STATUSES" :key="s" class="report-count" :data-status="s">
          <strong>{{ report.by_status[s] }}</strong> {{ STATUS_NAMES[s] }}
        </li>
        <li class="report-count report-blocked"><strong>{{ report.blocked }}</strong> Blocked</li>
        <li class="report-count report-overdue-count" :class="{ overdue: report.overdue.length > 0 }">
          <strong>{{ report.overdue.length }}</strong> Overdue
        </li>
      </ul>

      <h3 class="report-heading">Burndown</h3>
      <BurndownChart :points="report.burndown" />
      <p v-if="report.untracked > 0" class="muted report-untracked">
        {{ report.untracked }} finished {{ report.untracked === 1 ? 'task' : 'tasks' }} from before finish times were recorded
        {{ report.untracked === 1 ? 'is' : 'are' }} left out.
      </p>

      <template v-if="report.overdue.length > 0">
        <h3 class="report-heading">Overdue</h3>
        <ul class="rows report-overdue">
          <li v-for="t in report.overdue" :key="t.id" class="row">
            <div class="row-main">
              <span class="task-title">{{ t.title }}</span>
              <span class="muted"> · {{ t.assignee_email ?? 'unassigned' }}</span>
            </div>
            <span class="overdue">Overdue {{ t.due_date }}</span>
          </li>
        </ul>
      </template>

      <template v-if="report.workload.length > 0">
        <h3 class="report-heading">Workload</h3>
        <ul class="rows report-workload">
          <li v-for="w in report.workload" :key="w.assignee_id ?? 'none'" class="row">
            <span class="row-main">{{ w.email ?? 'Unassigned' }}</span>
            <span class="muted">{{ w.open }} open · {{ w.done }} done</span>
          </li>
        </ul>
      </template>

      <template v-if="report.milestones.length > 0">
        <h3 class="report-heading">Milestones</h3>
        <ul class="rows report-milestones">
          <li v-for="m in report.milestones" :key="m.id" class="row">
            <span class="row-main">{{ m.name }}<span v-if="m.due_date" class="muted"> · due {{ m.due_date }}</span></span>
            <span v-if="m.overdue" class="overdue">Overdue</span>
            <span class="muted">{{ m.done_count }} of {{ m.task_count }} done</span>
          </li>
        </ul>
      </template>
    </template>
  </section>
</template>
