<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import ActivityPanel from '../components/ActivityPanel.vue'
import MilestonesPanel from '../components/MilestonesPanel.vue'
import MembersPanel from '../components/MembersPanel.vue'
import ReportPanel from '../components/ReportPanel.vue'
import ProjectForm from '../components/ProjectForm.vue'
import TasksPanel from '../components/TasksPanel.vue'
import { ApiError } from '../http'
import { deleteProject, getProject, STATUS_LABELS, updateProject } from '../projectsApi'
import type { Project, ProjectInput } from '../projectsApi'

const props = defineProps<{
  projectId: number
}>()

const router = useRouter()
const project = ref<Project | null>(null)
const editing = ref<boolean>(false)
const confirming = ref<boolean>(false)
const error = ref<string>('')
const membersRevision = ref<number>(0)
const tasksRevision = ref<number>(0)
const projectRevision = ref<number>(0)

const canManage = computed(() => project.value?.role === 'owner' || project.value?.role === 'manager')

async function load() {
  const id = props.projectId
  try {
    const loaded = await getProject(id)
    if (id === props.projectId) project.value = loaded
    error.value = ''
  } catch (failure) {
    project.value = null
    error.value =
      failure instanceof ApiError && failure.status === 404 ? 'Project not found.' : 'Could not load the project.'
  }
}

watch(
  () => props.projectId,
  () => {
    project.value = null
    editing.value = false
    confirming.value = false
    void load()
  },
  { immediate: true },
)

async function onSave(input: ProjectInput) {
  try {
    project.value = await updateProject(props.projectId, input)
    editing.value = false
    error.value = ''
    projectRevision.value++
  } catch {
    error.value = 'Could not save the project.'
  }
}

async function onDelete() {
  try {
    await deleteProject(props.projectId)
    await router.push({ name: 'projects' })
  } catch {
    error.value = 'Could not delete the project.'
  }
}
</script>

<template>
  <main class="page">
    <RouterLink class="back-link" :to="{ name: 'projects' }">← All projects</RouterLink>
    <p v-if="error" class="page-error" role="alert">{{ error }}</p>
    <template v-if="project">
      <section class="panel project-summary">
        <header class="page-header">
          <h1>{{ project.name }}</h1>
          <span class="badge" :class="{ 'badge-active': project.status === 'active' }">{{ STATUS_LABELS[project.status] }}</span>
        </header>
        <template v-if="!editing">
          <p v-if="project.description" class="muted">{{ project.description }}</p>
          <p v-if="project.start_date || project.due_date" class="muted">
            <template v-if="project.start_date">Starts {{ project.start_date }} </template>
            <template v-if="project.due_date">Due {{ project.due_date }}</template>
          </p>
          <div v-if="canManage" class="actions">
            <button type="button" class="button-secondary edit-project" @click="editing = true">Edit project</button>
            <template v-if="project.role === 'owner'">
              <button v-if="!confirming" type="button" class="button-ghost delete-project" @click="confirming = true">
                Delete project
              </button>
              <template v-else>
                <button type="button" class="button-ghost confirm-delete" @click="onDelete">Delete it and all its tasks</button>
                <button type="button" class="button-secondary" @click="confirming = false">Keep it</button>
              </template>
            </template>
          </div>
        </template>
        <ProjectForm v-else :initial="project" submit-label="Save" @save="onSave" @cancel="editing = false" />
      </section>
      <TasksPanel
        :key="`tasks-${project.id}`"
        :project-id="project.id"
        :readonly="project.role === 'viewer'"
        :revision="membersRevision"
        @changed="tasksRevision++"
      />
      <ReportPanel :key="`report-${project.id}`" :project-id="project.id" :revision="tasksRevision" />
      <MilestonesPanel
        :key="`milestones-${project.id}`"
        :project-id="project.id"
        :role="project.role"
        :revision="tasksRevision"
        @changed="membersRevision++"
      />
      <MembersPanel
        :key="`members-${project.id}`"
        :project-id="project.id"
        :role="project.role"
        @changed="load"
        @updated="membersRevision++"
        @left="router.push({ name: 'projects' })"
      />
      <ActivityPanel
        :key="`activity-${project.id}`"
        :project-id="project.id"
        :revision="tasksRevision + membersRevision + projectRevision"
      />
    </template>
  </main>
</template>
