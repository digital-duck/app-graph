<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { fetchCurrentUser } from '../authApi'
import TaskMeta from '../components/TaskMeta.vue'
import { listProjects } from '../projectsApi'
import type { Project } from '../projectsApi'
import { listTags, searchTasks } from '../searchApi'
import type { TaskHit } from '../searchApi'
import { STATUS_NAMES, STATUSES } from '../tasksApi'

const PAGE = 20

const filters = reactive({
  q: '',
  projectId: null as number | null,
  tag: '',
  status: '' as '' | (typeof STATUSES)[number],
  mine: false,
})
const projects = ref<Project[]>([])
const tags = ref<string[]>([])
const myId = ref<number | null>(null)
const hits = ref<TaskHit[]>([])
const total = ref<number>(0)
const offset = ref<number>(0)
const loading = ref<boolean>(true)
const searched = ref<boolean>(false)
const error = ref<string>('')

const lastPage = computed(() => offset.value + PAGE >= total.value)
const shown = computed(() => (total.value === 0 ? '0 results' : `${offset.value + 1}–${offset.value + hits.value.length} of ${total.value}`))

async function run() {
  loading.value = true
  try {
    const result = await searchTasks({
      q: filters.q,
      projectId: filters.projectId,
      tag: filters.tag,
      status: filters.status,
      assigneeId: filters.mine ? myId.value : null,
      limit: PAGE,
      offset: offset.value,
    })
    hits.value = result.items
    total.value = result.total
    error.value = ''
    searched.value = true
  } catch {
    error.value = 'Could not search. Is the backend running?'
  }
  loading.value = false
}

function submit() {
  offset.value = 0
  void run()
}

function turn(by: number) {
  offset.value = Math.max(0, offset.value + by * PAGE)
  void run()
}

// tags belong to a project: offer them once one is chosen, and forget a tag the new project lacks
watch(
  () => filters.projectId,
  async (id) => {
    filters.tag = ''
    tags.value = []
    if (id === null) return
    try {
      tags.value = await listTags(id)
    } catch {
      tags.value = []
    }
  },
)

onMounted(async () => {
  try {
    const [list, me] = await Promise.all([listProjects(), fetchCurrentUser()])
    projects.value = list
    myId.value = me.id
  } catch {
    error.value = 'Could not load your projects.'
  }
  await run()
})
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Search</h1>
    </header>
    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent="submit">
        <label class="field field-wide">
          Words
          <input v-model="filters.q" name="q" type="text" maxlength="200" autocomplete="off" placeholder="Title or description" />
        </label>
        <label class="field">
          Project
          <select v-model="filters.projectId" name="project">
            <option :value="null">All projects</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </label>
        <label v-if="filters.projectId !== null && tags.length > 0" class="field">
          Tag
          <select v-model="filters.tag" name="tag">
            <option value="">Any tag</option>
            <option v-for="t in tags" :key="t" :value="t">{{ t }}</option>
          </select>
        </label>
        <label class="field">
          Status
          <select v-model="filters.status" name="status">
            <option value="">Any status</option>
            <option v-for="s in STATUSES" :key="s" :value="s">{{ STATUS_NAMES[s] }}</option>
          </select>
        </label>
        <label class="field search-mine">
          <span><input v-model="filters.mine" name="mine" type="checkbox" /> Assigned to me</span>
        </label>
        <div class="actions">
          <button type="submit" class="button-primary">Search</button>
        </div>
      </form>
    </section>

    <section class="panel search-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="muted">Searching…</p>
      <template v-else-if="searched">
        <p class="muted search-count">{{ shown }}</p>
        <p v-if="hits.length === 0" class="empty">No tasks match.</p>
        <ul v-else class="rows">
          <li v-for="hit in hits" :key="hit.id" class="row search-hit">
            <div class="row-main">
              <RouterLink class="project-link" :to="{ name: 'project', params: { id: hit.project_id } }">{{ hit.title }}</RouterLink>
              <span class="muted search-project">{{ hit.project_name }}</span>
              <TaskMeta :task="hit" />
            </div>
            <span class="badge" :class="{ 'badge-active': hit.status === 'done' }">{{ STATUS_NAMES[hit.status] }}</span>
          </li>
        </ul>
        <div v-if="total > PAGE" class="actions">
          <button type="button" class="button-secondary search-prev" :disabled="offset === 0" @click="turn(-1)">Previous</button>
          <button type="button" class="button-secondary search-next" :disabled="lastPage" @click="turn(1)">Next</button>
        </div>
      </template>
    </section>
  </main>
</template>
