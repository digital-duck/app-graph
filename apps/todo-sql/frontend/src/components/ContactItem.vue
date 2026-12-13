<script setup lang="ts">
import { computed } from 'vue';
import { RouterLink } from 'vue-router';
import { DETAIL_KINDS, DETAIL_NAMES, detailLink } from '../contactsApi';
import type { Contact, Detail } from '../contactsApi';

const props = defineProps<{ contact: Contact }>();

const emit = defineEmits<{
  edit: [contact: Contact];
  remove: [contact: Contact];
}>();

const roleText = computed(() =>
  [props.contact.job_title, props.contact.organisation].filter((part) => part !== '').join(' · '),
);

const orderedDetails = computed<Detail[]>(() =>
  DETAIL_KINDS.flatMap((kind) => props.contact.details.filter((detail) => detail.kind === kind)),
);
</script>

<template>
  <li class="row contact-item" :data-kind="contact.kind">
    <div class="row-main">
      <span class="contact-name">{{ contact.name }}</span>
      <span v-if="contact.kind === 'organisation'" class="badge contact-kind">Organisation</span>
      <span v-if="roleText" class="muted contact-role">{{ roleText }}</span>
      <p class="muted contact-scope">{{ contact.project_name ?? 'Personal' }}</p>
    </div>
    <dl v-if="orderedDetails.length > 0" class="contact-details">
      <div v-for="(detail, index) in orderedDetails" :key="index" class="contact-detail" :data-kind="detail.kind">
        <dt class="muted">
          {{ DETAIL_NAMES[detail.kind] }}<span v-if="detail.label"> ({{ detail.label }})</span>
        </dt>
        <dd>
          <a
            v-if="detailLink(detail)"
            :href="detailLink(detail) ?? undefined"
            :target="detail.kind === 'url' ? '_blank' : undefined"
            rel="noopener noreferrer"
          >{{ detail.value }}</a>
          <span v-else class="detail-text">{{ detail.value }}</span>
        </dd>
      </div>
    </dl>
    <p v-if="contact.notes" class="contact-notes">{{ contact.notes }}</p>
    <span v-for="tag in contact.tags" :key="tag" class="badge tag">{{ tag }}</span>
    <template v-if="contact.tasks.length > 0">
      <p class="muted contact-tasks">
        Tasks:
        <RouterLink
          v-for="task in contact.tasks"
          :key="task.id"
          class="contact-task"
          :to="{ name: 'project', params: { id: task.project_id } }"
        >{{ task.title }}</RouterLink>
      </p>
    </template>
    <template v-if="contact.linked_notes.length > 0">
      <p class="muted contact-linked-notes">
        Notes:
        <span v-for="note in contact.linked_notes" :key="note.id" class="contact-note">{{ note.title }}</span>
      </p>
    </template>
    <div v-if="contact.can_edit" class="actions">
      <button type="button" class="button-secondary contact-edit" @click="emit('edit', contact)">Edit</button>
      <button
        type="button"
        class="button-ghost contact-delete"
        :aria-label="`Delete ${contact.name}`"
        @click="emit('remove', contact)"
      >Delete</button>
    </div>
  </li>
</template>