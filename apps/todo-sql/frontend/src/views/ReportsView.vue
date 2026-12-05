<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { getProjectsProgress } from '../reportsApi'
import type { ProjectProgress } from '../reportsApi'
import { STATUS_LABELS } from '../projectsApi'
import type { ProjectStatus } from '../projectsApi'

const rows = ref<ProjectProgress[]>([])
const loading = ref<boolean>(true)
const error = ref<string>('')

onMounted(async () => {
  try {
    rows.value = await getProjectsProgress()
  } catch {
    error.value = 'Could not load the reports. Is the backend running?'
  }
  loading.value = false
})
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Reports</h1>
    </header>
    <section class="panel">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="muted">Loading…</p>
      <p v-else-if="!error && rows.length === 0" class="empty">No projects yet.</p>
      <ul v-else class="rows report-projects">
        <li v-for="p in rows" :key="p.project_id" class="row report-project">
          <div class="row-main">
            <RouterLink class="project-link" :to="{ name: 'project', params: { id: p.project_id } }">{{ p.name }}</RouterLink>
            <span class="muted"> · {{ STATUS_LABELS[p.status as ProjectStatus] ?? p.status }}</span>
          </div>
          <progress class="progress-bar" max="100" :value="p.percent_done" :aria-label="`${p.name}: ${p.percent_done}% done`" />
          <span class="muted report-done">{{ p.done }} of {{ p.total }} done</span>
          <span v-if="p.overdue > 0" class="overdue report-overdue-badge">{{ p.overdue }} overdue</span>
        </li>
      </ul>
    </section>
  </main>
</template>
