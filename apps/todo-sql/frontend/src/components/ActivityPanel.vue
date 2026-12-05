<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { listActivity } from '../activityApi'
import type { Activity } from '../activityApi'
import { localTime } from '../dates'

const props = defineProps<{
  projectId: number
  // changes whenever something in the project does
  revision?: number
}>()

const entries = ref<Activity[]>([])
const more = ref<boolean>(false)
const loading = ref<boolean>(true)
const error = ref<string>('')

async function load() {
  try {
    const page = await listActivity(props.projectId)
    entries.value = page.items
    more.value = page.more
    error.value = ''
  } catch {
    error.value = 'Could not load the history.'
  }
  loading.value = false
}

async function older() {
  const last = entries.value[entries.value.length - 1]
  if (!last) return
  try {
    const page = await listActivity(props.projectId, last.id)
    entries.value = [...entries.value, ...page.items]
    more.value = page.more
    error.value = ''
  } catch {
    error.value = 'Could not load the history.'
  }
}

onMounted(load)
watch(() => props.revision, load)
</script>

<template>
  <section class="panel activity-panel">
    <header class="page-header">
      <h2>History</h2>
      <button type="button" class="button-ghost activity-refresh" @click="load">Refresh</button>
    </header>
    <p v-if="error" class="page-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <p v-else-if="!error && entries.length === 0" class="empty">No changes recorded yet.</p>
    <ol v-else class="activity-list">
      <li v-for="a in entries" :key="a.id" class="activity-entry" :data-action="a.action">
        <span class="activity-who">{{ a.actor_email ?? 'someone' }}</span>
        <span class="activity-what">{{ a.summary }}</span>
        <time class="muted activity-when">{{ localTime(a.created_at) }}</time>
      </li>
    </ol>
    <div v-if="more" class="actions">
      <button type="button" class="button-secondary activity-older" @click="older">Older</button>
    </div>
  </section>
</template>
