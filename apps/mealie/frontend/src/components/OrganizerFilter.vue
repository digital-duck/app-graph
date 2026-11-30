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
    @change="$emit('update:modelValue', ($event.target as HTMLSelectElement).value)"
  >
    <option value="">{{ label }}</option>
    <option v-for="opt in options" :key="opt.slug" :value="opt.slug">{{ opt.name }}</option>
  </select>
</template>

<style scoped>
select {
  padding: 0.375rem 0.75rem;
  border: 1px solid #ced4da;
  border-radius: 0.25rem;
  background-color: #fff;
  font-size: 1rem;
}
</style>