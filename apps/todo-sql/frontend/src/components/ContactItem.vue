<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { DETAIL_KINDS, DETAIL_NAMES, detailLink } from '../contactsApi'
import type { Contact } from '../contactsApi'

const props = defineProps<{
  contact: Contact
}>()

const emit = defineEmits<{
  edit: [contact: Contact]
  remove: [contact: Contact]
}>()

const role = computed(() => [props.contact.job_title, props.contact.organisation].filter((t) => t).join(' · '))
// emails together, then phones, addresses and web addresses; within a kind the saved order (primary first)
const details = computed(() => DETAIL_KINDS.flatMap((k) => props.contact.details.filter((d) => d.kind === k)))
</script>

<template>
  <li class="row contact-item" :data-kind="contact.kind">
    <div class="row-main">
      <span class="contact-name">{{ contact.name }}</span>
      <span v-if="contact.kind === 'organisation'" class="badge contact-kind">Organisation</span>
      <span v-if="role" class="muted contact-role">{{ role }}</span>
      <p class="muted contact-scope">{{ contact.project_name ?? 'Personal' }}</p>
      <dl v-if="details.length > 0" class="contact-details">
        <div v-for="(d, i) in details" :key="i" class="contact-detail" :data-kind="d.kind">
          <dt class="muted">{{ DETAIL_NAMES[d.kind] }}<span v-if="d.label"> ({{ d.label }})</span></dt>
          <dd>
            <a v-if="detailLink(d)" :href="detailLink(d)!" :target="d.kind === 'url' ? '_blank' : undefined" rel="noopener noreferrer">{{ d.value }}</a>
            <span v-else class="detail-text">{{ d.value }}</span>
          </dd>
        </div>
      </dl>
      <p v-if="contact.notes" class="contact-notes">{{ contact.notes }}</p>
      <span v-for="t in contact.tags" :key="t" class="badge tag">{{ t }}</span>
      <p v-if="contact.tasks.length > 0" class="muted contact-tasks">
        Tasks:
        <RouterLink v-for="t in contact.tasks" :key="t.id" class="contact-task" :to="{ name: 'project', params: { id: t.project_id } }">{{ t.title }}</RouterLink>
      </p>
      <p v-if="contact.linked_notes.length > 0" class="muted contact-linked-notes">
        Notes:
        <span v-for="n in contact.linked_notes" :key="n.id" class="contact-note">{{ n.title }}</span>
      </p>
    </div>
    <div v-if="contact.can_edit" class="actions">
      <button type="button" class="button-secondary contact-edit" @click="emit('edit', contact)">Edit</button>
      <button type="button" class="button-ghost contact-delete" :aria-label="`Delete ${contact.name}`" @click="emit('remove', contact)">Delete</button>
    </div>
  </li>
</template>
