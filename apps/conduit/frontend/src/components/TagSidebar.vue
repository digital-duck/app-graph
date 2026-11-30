<script setup lang="ts">
defineProps<{
  tags: string[]
  selectedTag: string
}>()

defineEmits<{
  selectTag: [tag: string]
}>()
</script>

<template>
  <div>
    <h4>Popular Tags</h4>
    <span
      v-for="tag in tags"
      :key="tag"
      @click="$emit('selectTag', tag)"
      :class="{ active: tag === selectedTag }"
    >
      {{ tag }}
    </span>
    <button v-if="selectedTag" @click="$emit('selectTag', '')">Clear</button>
  </div>
</template>

<style scoped>
span {
  cursor: pointer;
  margin: 0 4px;
}

span.active {
  font-weight: bold;
}
</style>