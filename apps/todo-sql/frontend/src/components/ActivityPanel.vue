<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';
import { listActivity, type Activity } from '../activityApi';
import { localTime } from '../dates';

const props = defineProps<{
  projectId: number;
  revision?: number;
}>();

const entries = ref<Activity[]>([]);
const more = ref(false);
const loading = ref(false);
const failed = ref(false);

// A newer request supersedes any response still in flight.
let latestRequest = 0;

async function load(before?: number): Promise<void> {
  const request = ++latestRequest;
  loading.value = true;
  failed.value = false;
  try {
    const page =
      before === undefined
        ? await listActivity(props.projectId)
        : await listActivity(props.projectId, before);
    if (request !== latestRequest) return;
    entries.value = before === undefined ? page.items : [...entries.value, ...page.items];
    more.value = page.more;
  } catch {
    if (request !== latestRequest) return;
    failed.value = true;
  } finally {
    if (request === latestRequest) loading.value = false;
  }
}

function loadOlder(): void {
  const last = entries.value[entries.value.length - 1];
  if (last) void load(last.id);
}

onMounted(() => load());

watch(
  () => props.revision,
  () => load(),
);
</script>

<template>
  <section class="panel activity-panel">
    <header class="page-header">
      <h2>History</h2>
      <button type="button" class="button-ghost activity-refresh" @click="load()">Refresh</button>
    </header>

    <p v-if="failed" class="page-error" role="alert">Could not load the history.</p>
    <p v-if="loading" class="muted">Loading…</p>
    <p v-else-if="!failed && entries.length === 0" class="empty">No changes recorded yet.</p>

    <ol v-if="entries.length > 0" class="activity-list">
      <li v-for="entry in entries" :key="entry.id" class="activity-entry" :data-action="entry.action">
        <span class="activity-who">{{ entry.actor_email ?? 'someone' }}</span>
        <span class="activity-what">{{ entry.summary }}</span>
        <time class="muted activity-when">{{ localTime(entry.created_at) }}</time>
      </li>
    </ol>

    <div v-if="more" class="actions">
      <button type="button" class="button-secondary activity-older" :disabled="loading" @click="loadOlder">
        Older
      </button>
    </div>
  </section>
</template>