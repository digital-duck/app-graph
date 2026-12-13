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
const notFound = ref<boolean>(false);
const loadError = ref<string>('');
const actionError = ref<string>('');
const editing = ref<boolean>(false);
const confirmingDelete = ref<boolean>(false);
const tasksRevision = ref<number>(0);
const milestonesRevision = ref<number>(0);
const saveRevision = ref<number>(0);

const activityRevision = computed<number>(
  () => tasksRevision.value + milestonesRevision.value + saveRevision.value,
);
const isOwner = computed<boolean>(() => project.value?.role === 'owner');
const canEdit = computed<boolean>(() => project.value?.role === 'owner' || project.value?.role === 'manager');

let latestRequest = 0;

function goToProjects(): void {
  void router.push('/projects');
}

async function load(): Promise<void> {
  const requestId = ++latestRequest;
  try {
    const loaded = await getProject(props.projectId);
    if (requestId !== latestRequest) return;
    project.value = loaded;
    notFound.value = false;
    loadError.value = '';
  } catch (e) {
    if (requestId !== latestRequest) return;
    if (e instanceof ApiError && e.status === 404) {
      project.value = null;
      notFound.value = true;
      loadError.value = '';
    } else {
      loadError.value = 'Could not load the project.';
    }
  }
}

function reset(): void {
  project.value = null;
  notFound.value = false;
  loadError.value = '';
  actionError.value = '';
  editing.value = false;
  confirmingDelete.value = false;
  tasksRevision.value = 0;
  milestonesRevision.value = 0;
  saveRevision.value = 0;
}

async function onSave(input: ProjectInput): Promise<void> {
  actionError.value = '';
  try {
    project.value = await updateProject(props.projectId, input);
    editing.value = false;
    saveRevision.value += 1;
  } catch {
    actionError.value = 'Could not save the project.';
  }
}

async function onConfirmDelete(): Promise<void> {
  actionError.value = '';
  try {
    await deleteProject(props.projectId);
    goToProjects();
  } catch {
    actionError.value = 'Could not delete the project.';
  }
}

function onTasksChanged(): void {
  milestonesRevision.value += 1;
}

function onMilestonesChanged(): void {
  tasksRevision.value += 1;
}

function onMembersUpdated(): void {
  tasksRevision.value += 1;
}

onMounted(load);
watch(
  () => props.projectId,
  () => {
    reset();
    void load();
  },
);
</script>

<template>
  <main class="page">
    <RouterLink class="back-link" to="/projects">Back to projects</RouterLink>

    <p v-if="notFound" class="page-error" role="alert">Project not found.</p>
    <p v-else-if="loadError && !project" class="page-error" role="alert">{{ loadError }}</p>
    <p v-else-if="!project" class="muted">Loading…</p>

    <template v-else>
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

        <p v-if="loadError" class="page-error" role="alert">{{ loadError }}</p>
        <p v-if="actionError" class="page-error" role="alert">{{ actionError }}</p>

        <ProjectForm
          v-if="editing"
          :initial="project"
          submit-label="Save"
          @save="onSave"
          @cancel="editing = false"
        />

        <div v-else class="actions">
          <button v-if="canEdit" type="button" class="edit-project" @click="editing = true">Edit</button>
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
              <button type="button" class="confirm-delete" @click="onConfirmDelete">
                Yes, delete this project
              </button>
              <button type="button" class="keep-project" @click="confirmingDelete = false">
                Keep project
              </button>
            </template>
          </template>
        </div>
      </section>

      <TasksPanel
        :key="`tasks-${projectId}`"
        :project-id="projectId"
        :readonly="project.role === 'viewer'"
        :revision="tasksRevision"
        @changed="onTasksChanged"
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
        @changed="onMilestonesChanged"
      />
      <MembersPanel
        :key="`members-${projectId}`"
        :project-id="projectId"
        :role="project.role"
        @changed="load"
        @left="goToProjects"
        @updated="onMembersUpdated"
      />
      <ActivityPanel
        :key="`activity-${projectId}`"
        :project-id="projectId"
        :revision="activityRevision"
      />
    </template>
  </main>
</template>