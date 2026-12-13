<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import ActivityPanel from '../components/ActivityPanel.vue';
import MembersPanel from '../components/MembersPanel.vue';
import MilestonesPanel from '../components/MilestonesPanel.vue';
import ProjectForm from '../components/ProjectForm.vue';
import ReportPanel from '../components/ReportPanel.vue';
import TasksPanel from '../components/TasksPanel.vue';
import { ApiError } from '../http';
import { deleteProject, getProject, STATUS_LABELS, updateProject } from '../projectsApi';
import type { Project, ProjectInput } from '../projectsApi';

const props = defineProps<{ projectId: number }>();

const router = useRouter();

const project = ref<Project | null>(null);
const notFound = ref(false);
const error = ref('');
const loading = ref(true);
const editing = ref(false);
const confirmingDelete = ref(false);
const tasksRevision = ref(0);
const milestonesRevision = ref(0);
const saveRevision = ref(0);

let latestLoad = 0;

const canEdit = computed(() => project.value?.role === 'owner' || project.value?.role === 'manager');
const isOwner = computed(() => project.value?.role === 'owner');
const activityRevision = computed(
  () => tasksRevision.value + milestonesRevision.value + saveRevision.value,
);

async function load(): Promise<void> {
  const ticket = ++latestLoad;
  try {
    const loaded = await getProject(props.projectId);
    if (ticket !== latestLoad) return;
    project.value = loaded;
    notFound.value = false;
    error.value = '';
  } catch (cause) {
    if (ticket !== latestLoad) return;
    if (cause instanceof ApiError && cause.status === 404) {
      project.value = null;
      notFound.value = true;
      error.value = '';
    } else {
      error.value = 'Could not load the project.';
    }
  } finally {
    if (ticket === latestLoad) loading.value = false;
  }
}

function reloadForProject(): void {
  project.value = null;
  notFound.value = false;
  error.value = '';
  loading.value = true;
  editing.value = false;
  confirmingDelete.value = false;
  void load();
}

async function save(input: ProjectInput): Promise<void> {
  try {
    project.value = await updateProject(props.projectId, input);
  } catch {
    error.value = 'Could not save the project.';
    return;
  }
  error.value = '';
  editing.value = false;
  saveRevision.value += 1;
}

async function confirmDelete(): Promise<void> {
  try {
    await deleteProject(props.projectId);
  } catch {
    error.value = 'Could not delete the project.';
    return;
  }
  await router.push('/projects');
}

function goToProjects(): void {
  void router.push('/projects');
}

onMounted(load);
watch(() => props.projectId, reloadForProject);
</script>

<template>
  <main class="page">
    <RouterLink class="back-link" to="/projects">Back to projects</RouterLink>

    <p v-if="notFound" class="page-error" role="alert">Project not found.</p>
    <template v-else>
      <p v-if="loading" class="muted">Loading…</p>
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>

      <template v-if="project">
        <section class="panel">
          <header class="page-header">
            <h1>{{ project.name }}</h1>
            <span class="badge" :class="{ 'badge-active': project.status === 'active' }">
              {{ STATUS_LABELS[project.status] }}
            </span>
          </header>
          <p v-if="project.description">{{ project.description }}</p>
          <p v-if="project.start_date || project.due_date" class="muted">
            <template v-if="project.start_date">Starts {{ project.start_date }}</template>
            <template v-if="project.start_date && project.due_date"> · </template>
            <template v-if="project.due_date">Due {{ project.due_date }}</template>
          </p>

          <div v-if="canEdit && !editing" class="actions">
            <button type="button" class="edit-project" @click="editing = true">Edit</button>
            <template v-if="isOwner">
              <button
                v-if="!confirmingDelete"
                type="button"
                class="delete-project"
                @click="confirmingDelete = true"
              >
                Delete
              </button>
              <template v-else>
                <button type="button" class="confirm-delete" @click="confirmDelete">
                  Delete this project permanently
                </button>
                <button type="button" class="keep-project" @click="confirmingDelete = false">
                  Keep
                </button>
              </template>
            </template>
          </div>

          <ProjectForm
            v-if="editing"
            :initial="project"
            submit-label="Save"
            @save="save"
            @cancel="editing = false"
          />
        </section>

        <TasksPanel
          :key="`tasks-${projectId}`"
          :project-id="projectId"
          :readonly="project.role === 'viewer'"
          :revision="tasksRevision"
          @changed="milestonesRevision += 1"
        />
        <ReportPanel
          :key="`report-${projectId}`"
          :project-id="projectId"
          :revision="milestonesRevision"
        />
        <MilestonesPanel
          :key="`milestones-${projectId}`"
          :project-id="projectId"
          :role="project.role"
          :revision="milestonesRevision"
          @changed="tasksRevision += 1"
        />
        <MembersPanel
          :key="`members-${projectId}`"
          :project-id="projectId"
          :role="project.role"
          @changed="load"
          @left="goToProjects"
          @updated="tasksRevision += 1"
        />
        <ActivityPanel
          :key="`activity-${projectId}`"
          :project-id="projectId"
          :revision="activityRevision"
        />
      </template>
    </template>
  </main>
</template>