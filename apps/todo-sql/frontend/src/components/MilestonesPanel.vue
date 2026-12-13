<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import type { Role } from '../projectsApi';
import { createMilestone, deleteMilestone, listMilestones } from '../milestonesApi';
import type { Milestone } from '../milestonesApi';

const props = defineProps<{
  projectId: number;
  role: Role;
  revision?: number;
}>();

const emit = defineEmits<{
  changed: [];
}>();

const milestones = ref<Milestone[]>([]);
const loading = ref(true);
const error = ref('');
const name = ref('');
const dueDate = ref('');

const canEdit = computed(() => props.role === 'owner' || props.role === 'manager');
const trimmedName = computed(() => name.value.trim());

async function load(): Promise<void> {
  try {
    milestones.value = await listMilestones(props.projectId);
    error.value = '';
  } catch {
    error.value = 'Could not load milestones.';
  } finally {
    loading.value = false;
  }
}

async function add(): Promise<void> {
  if (!trimmedName.value) return;
  try {
    await createMilestone(props.projectId, {
      name: trimmedName.value,
      due_date: dueDate.value || null,
    });
  } catch {
    error.value = 'Could not add the milestone.';
    return;
  }
  name.value = '';
  dueDate.value = '';
  error.value = '';
  emit('changed');
  await load();
}

async function remove(milestone: Milestone): Promise<void> {
  try {
    await deleteMilestone(props.projectId, milestone.id);
  } catch {
    error.value = 'Could not delete the milestone.';
    return;
  }
  milestones.value = milestones.value.filter((item) => item.id !== milestone.id);
  error.value = '';
  emit('changed');
}

onMounted(load);
watch(() => props.revision, load);
</script>

<template>
  <section class="panel milestones-panel">
    <h2>Milestones</h2>
    <p v-if="loading" class="muted">Loading…</p>
    <p v-if="error" class="page-error" role="alert">{{ error }}</p>
    <template v-if="!loading">
      <p v-if="milestones.length === 0 && !error" class="empty">No milestones yet.</p>
      <ul v-if="milestones.length > 0" class="rows">
        <li v-for="milestone in milestones" :key="milestone.id" class="row">
          <div class="row-main">
            <strong>{{ milestone.name }}</strong>
            <span class="muted milestone-progress">
              {{ milestone.done_count }} of {{ milestone.task_count }} done<template v-if="milestone.due_date"> · due {{ milestone.due_date }}</template>
            </span>
          </div>
          <button
            v-if="canEdit"
            type="button"
            class="button-ghost"
            :aria-label="`Delete ${milestone.name}`"
            @click="remove(milestone)"
          >
            Delete
          </button>
        </li>
      </ul>
    </template>
    <form v-if="canEdit" class="inline-form" @submit.prevent="add">
      <input v-model="name" name="name" type="text" aria-label="Milestone name" />
      <input v-model="dueDate" name="due_date" type="date" aria-label="Milestone due date" />
      <button type="submit" class="button-primary" :disabled="!trimmedName">Add</button>
    </form>
  </section>
</template>