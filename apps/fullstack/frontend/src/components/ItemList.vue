<script setup lang="ts">
import type { ItemPublic } from '../api'

defineProps<{
  items: ItemPublic[]
}>()

defineEmits<{
  edit: [item: ItemPublic]
  delete: [id: string]
}>()
</script>

<template>
  <div v-if="items.length === 0">No items yet.</div>
  <table v-else>
    <tr v-for="item in items" :key="item.id">
      <td>{{ item.title }}</td>
      <td>{{ item.description ?? '' }}</td>
      <td>
        <button @click="$emit('edit', item)">Edit</button>
        <button @click="$emit('delete', item.id)">Delete</button>
      </td>
    </tr>
  </table>
</template>

<style scoped>
</style>