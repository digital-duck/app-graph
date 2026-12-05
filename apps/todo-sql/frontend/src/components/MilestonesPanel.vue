<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { createMilestone, deleteMilestone, listMilestones } from '../milestonesApi'
import type { Milestone } from '../milestonesApi'
import type { Role } from '../projectsApi'

const props = defineProps<{
  projectId: number
  role: Role
  // changes whenever tasks do: the counts come from them
  revision?: number
}>()

const emit = defineEmits<{
  // a milestone was added or removed: tasks may have lost theirs
  changed: []
}>()

const milestones = ref<Milestone[]>([])
const name = ref<string>('')
const dueDate = ref<string>('')
const loading = ref<boolean>(true)
const error = ref<string>('')

const canManage = computed(() => props.role === 'owner' || props.role === 'manager')

async function attempt(failure: string, action: () => Promise<void>) {
  try {
    await action()
    error.value = ''
  } catch {
    error.value = failure
  }
}

onMounted(async () => {
  await attempt('Could not load milestones.', async () => {
    milestones.value = await listMilestones(props.projectId)
  })
  loading.value = false
})

watch(
  () => props.revision,
  () => attempt('Could not load milestones.', async () => {
    milestones.value = await listMilestones(props.projectId)
  }),
)

async function onAdd() {
  const trimmed = name.value.trim()
  if (!trimmed) return
  await attempt('Could not add the milestone.', async () => {
    await createMilestone(props.projectId, { name: trimmed, due_date: dueDate.value || null })
    milestones.value = await listMilestones(props.projectId)
    name.value = ''
    dueDate.value = ''
    emit('changed')
  })
}

async function onDelete(milestone: Milestone) {
  await attempt('Could not delete the milestone.', async () => {
    await deleteMilestone(props.projectId, milestone.id)
    milestones.value = milestones.value.filter((m) => m.id !== milestone.id)
    emit('changed')
  })
}
</script>

<template>
  <section class="panel milestones-panel">
    <h2>Milestones</h2>
    <p v-if="error" class="page-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <p v-else-if="milestones.length === 0" class="empty">No milestones yet.</p>
    <ul v-else class="rows">
      <li v-for="m in milestones" :key="m.id" class="row">
        <div class="row-main">
          <strong>{{ m.name }}</strong>
          <span class="muted milestone-progress">{{ m.done_count }} of {{ m.task_count }} done<template v-if="m.due_date"> · due {{ m.due_date }}</template></span>
        </div>
        <button
          v-if="canManage"
          type="button"
          class="button-ghost"
          :aria-label="`Delete ${m.name}`"
          @click="onDelete(m)"
        >
          Delete
        </button>
      </li>
    </ul>
    <form v-if="canManage" class="inline-form" @submit.prevent="onAdd">
      <input v-model="name" name="name" type="text" placeholder="New milestone" aria-label="Milestone name" maxlength="200" autocomplete="off" />
      <input v-model="dueDate" name="due_date" type="date" aria-label="Milestone due date" />
      <button type="submit" class="button-primary" :disabled="!name.trim()">Add</button>
    </form>
  </section>
</template>
