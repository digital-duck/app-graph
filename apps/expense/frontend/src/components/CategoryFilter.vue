<script setup lang="ts">
defineProps<{
  modelValue: string
  categories: string[]
}>()

defineEmits<{
  'update:modelValue': [value: string]
}>()
</script>

<template>
  <select
    :value="modelValue"
    @change="$emit('update:modelValue', ($event.target as HTMLSelectElement).value)"
  >
    <option value="">All Categories</option>
    <option v-for="cat in categories" :key="cat" :value="cat">{{ cat }}</option>
  </select>
</template>

<style scoped>
</style>