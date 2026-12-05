<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import ProjectForm from '../components/ProjectForm.vue'
import { createProject, listProjects, STATUS_LABELS } from '../projectsApi'
import type { Project, ProjectInput } from '../projectsApi'

const router = useRouter()
const projects = ref<Project[]>([])
const loading = ref<boolean>(true)
const creating = ref<boolean>(false)
const error = ref<string>('')

onMounted(async () => {
  try {
    projects.value = await listProjects()
  } catch {
    error.value = 'Could not load projects. Is the backend running?'
  }
  loading.value = false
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
    <section class="panel">
      <header class="page-header">
        <h1>Projects</h1>
        <button v-if="!creating" type="button" class="button-primary new-project" @click="creating = true">New project</button>
      </header>
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <ProjectForm v-if="creating" submit-label="Create project" @save="onCreate" @cancel="creating = false" />
      <p v-if="loading" class="muted">Loading…</p>
      <ul v-else-if="projects.length > 0" class="rows">
        <li v-for="project in projects" :key="project.id" class="row">
          <div class="row-main">
            <RouterLink class="project-link" :to="{ name: 'project', params: { id: project.id } }">{{ project.name }}</RouterLink>
            <p class="muted">
              {{ project.open_task_count }} open of {{ project.task_count }} tasks
              <template v-if="project.due_date"> · due {{ project.due_date }}</template>
            </p>
          </div>
          <span class="badge" :class="{ 'badge-active': project.status === 'active' }">{{ STATUS_LABELS[project.status] }}</span>
          <span class="badge">{{ project.role }}</span>
        </li>
      </ul>
      <p v-else-if="!error" class="muted">No projects yet. Create one, or ask to be added to one.</p>
    </section>
  </main>
</template>
