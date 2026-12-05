<script setup lang="ts">
import { reactive } from 'vue'
import { STATUS_LABELS } from '../projectsApi'
import type { ProjectInput } from '../projectsApi'

const props = defineProps<{
  initial?: ProjectInput
  submitLabel: string
}>()

const emit = defineEmits<{
  save: [project: ProjectInput]
  cancel: []
}>()

const form = reactive({
  name: props.initial?.name ?? '',
  description: props.initial?.description ?? '',
  status: props.initial?.status ?? ('active' as const),
  start_date: props.initial?.start_date ?? '',
  due_date: props.initial?.due_date ?? '',
})

const datesInOrder = () => !form.start_date || !form.due_date || form.due_date >= form.start_date

function onSubmit() {
  if (!form.name.trim() || !datesInOrder()) return
  emit('save', {
    name: form.name.trim(),
    description: form.description.trim(),
    status: form.status,
    start_date: form.start_date || null,
    due_date: form.due_date || null,
  })
}
</script>

<template>
  <form class="field-form" @submit.prevent="onSubmit">
    <label class="field field-wide">
      Name
      <input v-model="form.name" name="name" type="text" maxlength="200" autocomplete="off" required />
    </label>
    <label class="field field-wide">
      Description
      <textarea v-model="form.description" name="description" rows="2" maxlength="2000" />
    </label>
    <label class="field">
      Status
      <select v-model="form.status" name="status">
        <option v-for="(label, value) in STATUS_LABELS" :key="value" :value="value">{{ label }}</option>
      </select>
    </label>
    <label class="field">
      Start date
      <input v-model="form.start_date" name="start_date" type="date" />
    </label>
    <label class="field">
      Due date
      <input v-model="form.due_date" name="due_date" type="date" />
    </label>
    <p v-if="!datesInOrder()" class="page-error" role="alert">The due date is before the start date.</p>
    <div class="actions">
      <button type="submit" class="button-primary" :disabled="!form.name.trim() || !datesInOrder()">{{ submitLabel }}</button>
      <button type="button" class="button-secondary" @click="emit('cancel')">Cancel</button>
    </div>
  </form>
</template>
