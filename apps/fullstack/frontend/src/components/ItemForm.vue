<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { createItem, updateItem, type ItemPublic } from '../api'
import { useAuth } from '../auth'

const props = defineProps<{
  item: ItemPublic | null
}>()

const emit = defineEmits<{
  saved: [item: ItemPublic]
  cancelled: []
}>()

const { token } = useAuth()

const title = ref<string>('')
const description = ref<string>('')
const error = ref<string>('')

onMounted(() => {
  if (props.item !== null) {
    title.value = props.item.title
    description.value = props.item.description ?? ''
  }
})

async function handleSubmit(): Promise<void> {
  if (!title.value.trim()) {
    error.value = 'Title is required'
    return
  }
  error.value = ''
  try {
    const result: ItemPublic = props.item === null
      ? await createItem(token.value!, title.value, description.value || undefined)
      : await updateItem(token.value!, props.item.id, {
          title: title.value,
          description: description.value || undefined,
        })
    emit('saved', result)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to save item'
  }
}
</script>

<template>
  <form class="item-form" @submit.prevent="handleSubmit">
    <label class="field">
      <span>Title</span>
      <input v-model="title" type="text" />
    </label>
    <label class="field">
      <span>Description</span>
      <textarea v-model="description" rows="3" />
    </label>
    <p v-if="error" class="error">{{ error }}</p>
    <div class="actions">
      <button type="submit">Save</button>
      <button type="button" @click="emit('cancelled')">Cancel</button>
    </div>
  </form>
</template>

<style scoped>
.item-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.error {
  color: #c0392b;
  margin: 0;
}

.actions {
  display: flex;
  gap: 8px;
}
</style>