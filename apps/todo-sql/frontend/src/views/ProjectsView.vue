<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import ProjectForm from '../components/ProjectForm.vue'
import { getProjectsProgress } from '../reportsApi'
import type { ProjectProgress } from '../reportsApi'
import { createProject, listProjects, ROLES, STATUS_LABELS } from '../projectsApi'
import type { Project, ProjectInput } from '../projectsApi'

const router = useRouter()
const projects = ref<Project[]>([])
const loading = ref<boolean>(true)
const creating = ref<boolean>(false)
const error = ref<string>('')
// how far each project is: a failure only leaves the bars out
const progress = ref<Record<number, ProjectProgress>>({})
const filters = reactive({ q: '', status: '' as '' | Project['status'], role: '', overdue: false })

// the list is short and already loaded, so the filters apply as they change
const shown = computed(() => {
  const words = filters.q.toLowerCase().split(/\s+/).filter(Boolean)
  return projects.value.filter(
    (p) =>
      (!filters.status || p.status === filters.status) &&
      (!filters.role || p.role === filters.role) &&
      (!filters.overdue || (progress.value[p.id]?.overdue ?? 0) > 0) &&
      words.every((w) => `${p.name} ${p.description}`.toLowerCase().includes(w)),
  )
})
const count = computed(() => (shown.value.length === 1 ? '1 project' : `${shown.value.length} projects`))

onMounted(async () => {
  try {
    projects.value = await listProjects()
  } catch {
    error.value = 'Could not load projects. Is the backend running?'
  }
  loading.value = false
  try {
    progress.value = Object.fromEntries((await getProjectsProgress()).map((r) => [r.project_id, r]))
  } catch {
    progress.value = {}
  }
})

async function onCreate(input: ProjectInput) {
  try {
    const created = await createProject(input)
    await router.push({ name: 'project', params: { id: created.id } })
  } catch {
    error.value = 'Could not create the project.'
  }
}
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Projects</h1>
      <button v-if="!creating" type="button" class="button-primary new-project" @click="creating = true">New project</button>
    </header>

    <section v-if="creating" class="panel project-editor">
      <ProjectForm submit-label="Create project" @save="onCreate" @cancel="creating = false" />
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent>
        <label class="field field-wide">
          Words
          <input v-model="filters.q" name="q" type="text" maxlength="200" autocomplete="off" placeholder="Name or description" />
        </label>
        <label class="field">
          Status
          <select v-model="filters.status" name="status">
            <option value="">Any status</option>
            <option v-for="(label, value) in STATUS_LABELS" :key="value" :value="value">{{ label }}</option>
          </select>
        </label>
        <label class="field">
          My role
          <select v-model="filters.role" name="role">
            <option value="">Any role</option>
            <option v-for="r in ROLES" :key="r" :value="r">{{ r }}</option>
          </select>
        </label>
        <label class="field search-mine">
          <span><input v-model="filters.overdue" name="overdue" type="checkbox" /> Overdue only</span>
        </label>
        <div class="actions">
          <button type="submit" class="button-primary">Search</button>
        </div>
      </form>
    </section>

    <section class="panel project-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="muted">Loading…</p>
      <template v-else-if="!error">
        <p class="muted project-count">{{ count }}</p>
        <ul v-if="shown.length > 0" class="rows">
          <li v-for="project in shown" :key="project.id" class="row">
            <div class="row-main">
              <RouterLink class="project-link" :to="{ name: 'project', params: { id: project.id } }">{{ project.name }}</RouterLink>
              <p class="muted">
                {{ project.open_task_count }} open of {{ project.task_count }} tasks
                <template v-if="project.due_date"> · due {{ project.due_date }}</template>
              </p>
            </div>
            <template v-if="progress[project.id]">
              <progress class="progress-bar" max="100" :value="progress[project.id].percent_done" :aria-label="`${project.name}: ${progress[project.id].percent_done}% done`" />
              <span class="muted report-done">{{ progress[project.id].done }} of {{ progress[project.id].total }} done</span>
              <span v-if="progress[project.id].overdue > 0" class="overdue report-overdue-badge">{{ progress[project.id].overdue }} overdue</span>
            </template>
            <span class="badge" :class="{ 'badge-active': project.status === 'active' }">{{ STATUS_LABELS[project.status] }}</span>
            <span class="badge">{{ project.role }}</span>
          </li>
        </ul>
        <p v-else-if="projects.length === 0" class="empty">No projects yet. Create one, or ask to be added to one.</p>
        <p v-else class="empty">No projects match.</p>
      </template>
    </section>
  </main>
</template>
