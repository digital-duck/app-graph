<script setup lang="ts">
import { ref, onMounted } from 'vue'
import type { ItemPublic } from '../api'
import { getItems, deleteItem, createItem, updateItem } from '../api'
import { useAuth } from '../auth'
import ItemForm from './ItemForm.vue'
import ItemList from './ItemList.vue'

const { token, logout } = useAuth()

const items = ref<ItemPublic[]>([])
const editItem = ref<ItemPublic | null>(null)
const showForm = ref<boolean>(false)

async function loadItems(): Promise<void> {
  const result = await getItems(token.value!, undefined, undefined)
  items.value = result.data
}

function handleCreate(): void {
  editItem.value = null
  showForm.value = true
}

function handleEdit(item: ItemPublic): void {
  editItem.value = item
  showForm.value = true
}

async function handleDelete(id: string): Promise<void> {
  await deleteItem(token.value!, id)
  await loadItems()
}

async function handleSaved(item: ItemPublic): Promise<void> {
  showForm.value = false
  editItem.value = null
  await loadItems()
}

function handleCancelled(): void {
  showForm.value = false
  editItem.value = null
}

function handleLogout(): void {
  logout()
}

onMounted(async () => {
  await loadItems()
})
</script>

<template>
  <div>
    <h1>Items</h1>
    <button @click="handleLogout">Logout</button>
    <button @click="handleCreate">New Item</button>
    <ItemForm v-if="showForm" :item="editItem" @saved="handleSaved" @cancelled="handleCancelled" />
    <ItemList v-else :items="items" @edit="handleEdit" @delete="handleDelete" />
  </div>
</template>

<style scoped>
</style>