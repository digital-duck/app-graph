<script setup lang="ts">
defineProps<{
  modelValue: string
  options: Array<{ slug: string; name: string }>
  label: string
}>()

defineEmits<{
  'update:modelValue': [slug: string]
}>()
</script>

<template>
  <select
    :value="modelValue"
    :aria-label="label"
    class="organizer-filter"
    @change="$emit('update:modelValue', ($event.target as HTMLSelectElement).value)"
  >
    <option value="">{{ label }}</option>
    <option v-for="opt in options" :key="opt.slug" :value="opt.slug">{{ opt.name }}</option>
  </select>
</template>

<style scoped>
.organizer-filter {
  padding: 0.375rem 0.75rem;
  border: 1px solid #d1d5db;
  border-radius: 0.375rem;
  background-color: #fff;
  font: inherit;
  cursor: pointer;
}
</style>