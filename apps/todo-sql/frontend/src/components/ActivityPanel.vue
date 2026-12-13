<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';
import { listActivity } from '../activityApi';
import type { Activity } from '../activityApi';
import { localTime } from '../dates';

const props = defineProps<{
  projectId: number;
  revision?: number;
}>();

const entries = ref<Activity[]>([]);
const more = ref<boolean>(false);
const loading = ref<boolean>(false);
const failed = ref<boolean>(false);

let latestRequest = 0;

async function load(): Promise<void> {
  const requestId = ++latestRequest;
  loading.value = true;
  failed.value = false;
  try {
    const page = await listActivity(props.projectId);
    if (requestId !== latestRequest) return;
    entries.value = page.items;
    more.value = page.more;
  } catch {
    if (requestId !== latestRequest) return;
    failed.value = true;
  } finally {
    if (requestId === latestRequest) loading.value = false;
  }
}

async function loadOlder(): Promise<void> {
  const last = entries.value[entries.value.length - 1];
  if (!last) return;
  const requestId = ++latestRequest;
  loading.value = true;
  failed.value = false;
  try {
    const page = await listActivity(props.projectId, last.id);
    if (requestId !== latestRequest) return;
    entries.value = [...entries.value, ...page.items];
    more.value = page.more;
  } catch {
    if (requestId !== latestRequest) return;
    failed.value = true;
  } finally {
    if (requestId === latestRequest) loading.value = false;
  }
}

onMounted(load);
watch(() => props.revision, load);
</script>

<template>
  <section class="panel activity-panel">
    <header class="page-header">
      <h2>History</h2>
      <button type="button" class="button-ghost activity-refresh" @click="load">Refresh</button>
    </header>
    <p v-if="failed" class="page-error" role="alert">Could not load the history.</p>
    <p v-if="loading" class="muted">Loading…</p>
    <p v-else-if="entries.length === 0 && !failed" class="empty">No changes recorded yet.</p>
    <ol v-if="entries.length > 0" class="activity-list">
      <li
        v-for="entry in entries"
        :key="entry.id"
        class="activity-entry"
        :data-action="entry.action"
      >
        <span class="activity-who">{{ entry.actor_email ?? 'someone' }}</span>
        <span class="activity-what">{{ entry.summary }}</span>
        <time class="muted activity-when">{{ localTime(entry.created_at) }}</time>
      </li>
    </ol>
    <div v-if="more" class="actions">
      <button type="button" class="button-secondary activity-older" :disabled="loading" @click="loadOlder">Older</button>
    </div>
  </section>
</template>