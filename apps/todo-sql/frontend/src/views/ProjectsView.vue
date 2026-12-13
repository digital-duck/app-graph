<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import ProjectForm from '../components/ProjectForm.vue';
import { ROLES, STATUS_LABELS, createProject, listProjects } from '../projectsApi';
import type { Project, ProjectInput, ProjectStatus, Role } from '../projectsApi';
import { getProjectsProgress } from '../reportsApi';

type ProgressEntry = Awaited<ReturnType<typeof getProjectsProgress>>[number];

const router = useRouter();

const projects = ref<Project[]>([]);
const progressByProject = ref<Map<number, ProgressEntry>>(new Map());
const loading = ref<boolean>(true);
const failed = ref<boolean>(false);
const creating = ref<boolean>(false);
const createFailed = ref<boolean>(false);

const words = ref<string>('');
const statusFilter = ref<ProjectStatus | ''>('');
const roleFilter = ref<Role | ''>('');
const overdueOnly = ref<boolean>(false);

const statusOptions = Object.entries(STATUS_LABELS) as [ProjectStatus, string][];

const filtered = computed<Project[]>(() => {
  const terms = words.value.toLowerCase().split(/\s+/).filter((term) => term !== '');
  return projects.value.filter((project) => {
    const haystack = `${project.name} ${project.description}`.toLowerCase();
    if (!terms.every((term) => haystack.includes(term))) return false;
    if (statusFilter.value !== '' && project.status !== statusFilter.value) return false;
    if (roleFilter.value !== '' && project.role !== roleFilter.value) return false;
    if (overdueOnly.value && (progressByProject.value.get(project.id)?.overdue ?? 0) <= 0) return false;
    return true;
  });
});

const countLabel = computed<string>(() =>
  filtered.value.length === 1 ? '1 project' : `${filtered.value.length} projects`,
);

async function onSave(input: ProjectInput): Promise<void> {
  createFailed.value = false;
  try {
    const created = await createProject(input);
    await router.push({ name: 'project', params: { id: created.id } });
  } catch {
    createFailed.value = true;
  }
}

onMounted(async () => {
  try {
    projects.value = await listProjects();
  } catch {
    failed.value = true;
    loading.value = false;
    return;
  }
  loading.value = false;
  try {
    const progress = await getProjectsProgress();
    progressByProject.value = new Map(progress.map((entry) => [entry.project_id, entry]));
  } catch {
    progressByProject.value = new Map();
  }
});
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Projects</h1>
      <button v-if="!creating" type="button" class="new-project button-primary" @click="creating = true">
        <span class="btn-icon" aria-hidden="true">+</span>
        <span class="btn-label">New project</span>
      </button>
    </header>

    <section v-if="creating" class="panel project-editor">
      <p v-if="createFailed" class="page-error" role="alert">Could not create the project.</p>
      <ProjectForm submit-label="Create project" @save="onSave" @cancel="creating = false" />
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent>
        <label class="field field-wide">
          Words
          <input v-model="words" type="text" name="q" />
        </label>
        <label class="field">
          Status
          <select v-model="statusFilter" name="status">
            <option value="">Any status</option>
            <option v-for="[value, label] in statusOptions" :key="value" :value="value">
              {{ label }}
            </option>
          </select>
        </label>
        <label class="field">
          My role
          <select v-model="roleFilter" name="role">
            <option value="">Any role</option>
            <option v-for="role in ROLES" :key="role" :value="role">{{ role }}</option>
          </select>
        </label>
        <label class="field search-mine">
          <input v-model="overdueOnly" type="checkbox" name="overdue" />
          Overdue only
        </label>
        <div class="actions">
          <button type="submit" class="button-primary">
            <span class="btn-icon" aria-hidden="true">🔍</span>
            <span class="btn-label">Search</span>
          </button>
        </div>
      </form>
    </section>

    <section class="panel project-results">
      <p v-if="!loading && !failed" class="muted project-count">{{ countLabel }}</p>
      <p v-if="loading">Loading…</p>
      <p v-else-if="failed" class="page-error" role="alert">Could not load projects. Is the backend running?</p>
      <p v-else-if="projects.length === 0">No projects yet. Create one with “New project”.</p>
      <p v-else-if="filtered.length === 0" class="empty">No projects match.</p>
      <ul v-else class="rows">
        <li v-for="project in filtered" :key="project.id" class="row">
          <div class="row-main">
            <RouterLink class="project-link" :to="{ name: 'project', params: { id: project.id } }">
              {{ project.name }}
            </RouterLink>
            <span class="muted">
              {{ project.open_task_count }} open of {{ project.task_count }} tasks<template
                v-if="project.due_date"
              > · due {{ project.due_date }}</template>
            </span>
            <template v-if="progressByProject.get(project.id)">
              <progress
                class="progress-bar"
                max="100"
                :value="progressByProject.get(project.id)?.percent_done"
                :aria-label="`${project.name}: ${progressByProject.get(project.id)?.percent_done}% done`"
              ></progress>
              <span class="muted report-done">
                {{ progressByProject.get(project.id)?.done }} of
                {{ progressByProject.get(project.id)?.total }} done
              </span>
              <span
                v-if="(progressByProject.get(project.id)?.overdue ?? 0) > 0"
                class="overdue report-overdue-badge"
              >
                {{ progressByProject.get(project.id)?.overdue }} overdue
              </span>
            </template>
          </div>
          <span class="actions">
            <span class="badge" :class="{ 'badge-active': project.status === 'active' }">
              {{ STATUS_LABELS[project.status] }}
            </span>
            <span class="badge">{{ project.role }}</span>
          </span>
        </li>
      </ul>
    </section>
  </main>
</template>