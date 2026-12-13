<script setup lang="ts">
import { computed, ref } from 'vue';
import { STATUS_LABELS } from '../projectsApi';
import type { ProjectInput, ProjectStatus } from '../projectsApi';

const props = defineProps<{
  initial?: ProjectInput;
  submitLabel: string;
}>();

const emit = defineEmits<{
  save: [project: ProjectInput];
  cancel: [];
}>();

const statusOptions = Object.entries(STATUS_LABELS) as [ProjectStatus, string][];

const name = ref<string>(props.initial?.name ?? '');
const description = ref<string>(props.initial?.description ?? '');
const status = ref<ProjectStatus>(props.initial?.status ?? 'active');
const startDate = ref<string>(props.initial?.start_date ?? '');
const dueDate = ref<string>(props.initial?.due_date ?? '');

const dueBeforeStart = computed<boolean>(
  () => startDate.value !== '' && dueDate.value !== '' && dueDate.value < startDate.value,
);

const canSubmit = computed<boolean>(() => name.value.trim() !== '' && !dueBeforeStart.value);

function onSubmit(): void {
  if (!canSubmit.value) return;
  emit('save', {
    name: name.value.trim(),
    description: description.value.trim(),
    status: status.value,
    start_date: startDate.value.trim() || null,
    due_date: dueDate.value.trim() || null,
  });
}
</script>

<template>
  <form class="field-form" @submit.prevent="onSubmit">
    <label class="field">
      Name
      <input v-model="name" type="text" name="name" />
    </label>
    <label class="field field-wide">
      Description
      <textarea v-model="description" name="description" rows="3"></textarea>
    </label>
    <label class="field">
      Status
      <select v-model="status" name="status">
        <option v-for="[value, label] in statusOptions" :key="value" :value="value">
          {{ label }}
        </option>
      </select>
    </label>
    <label class="field">
      Start date
      <input v-model="startDate" type="date" name="start_date" />
    </label>
    <label class="field">
      Due date
      <input v-model="dueDate" type="date" name="due_date" />
    </label>
    <p v-if="dueBeforeStart" class="page-error field-wide" role="alert">
      The due date is before the start date.
    </p>
    <div class="actions field-wide">
      <button type="submit" class="button-primary" :disabled="!canSubmit">
        {{ submitLabel }}
      </button>
      <button type="button" @click="emit('cancel')">Cancel</button>
    </div>
  </form>
</template>