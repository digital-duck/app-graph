<script setup lang="ts">
import { reactive } from 'vue'
import { CONTACT_KINDS, CONTACT_KIND_NAMES, DETAIL_KINDS, DETAIL_NAMES } from '../contactsApi'
import type { Contact, ContactInput, DetailKind } from '../contactsApi'
import type { Project } from '../projectsApi'

const MAX_DETAILS = 20

const props = defineProps<{
  // the contact being edited; without one the form adds a contact
  contact?: Contact | null
  // the projects a new contact may belong to (those where the user can write)
  projects: Project[]
}>()

const emit = defineEmits<{
  save: [input: ContactInput]
  cancel: []
}>()

let nextKey = 0
const row = (kind: DetailKind, label = '', value = '') => ({ key: nextKey++, kind, label, value })

const form = reactive({
  kind: props.contact?.kind ?? 'person',
  name: props.contact?.name ?? '',
  organisation: props.contact?.organisation ?? '',
  job_title: props.contact?.job_title ?? '',
  notes: props.contact?.notes ?? '',
  details: props.contact ? props.contact.details.map((d) => row(d.kind, d.label, d.value)) : [row('email')],
  tags: (props.contact?.tags ?? []).join(', '),
  projectId: props.contact?.project_id ?? (null as number | null),
})

const INPUT_TYPES: Record<DetailKind, string> = { email: 'email', phone: 'tel', address: 'text', url: 'url' }

function submit() {
  const name = form.name.trim()
  if (!name) return
  emit('save', {
    name,
    kind: form.kind,
    organisation: form.organisation.trim(),
    job_title: form.job_title.trim(),
    notes: form.notes,
    // rows left blank are not details
    details: form.details.map((d) => ({ kind: d.kind, label: d.label.trim(), value: d.value.trim() })).filter((d) => d.value),
    tags: form.tags.split(',').map((t) => t.trim()).filter((t) => t),
    projectId: form.projectId,
  })
}
</script>

<template>
  <form class="field-form contact-form" @submit.prevent="submit">
    <label class="field">
      Kind
      <select v-model="form.kind" name="kind">
        <option v-for="k in CONTACT_KINDS" :key="k" :value="k">{{ CONTACT_KIND_NAMES[k] }}</option>
      </select>
    </label>
    <label class="field field-wide">
      Name
      <input v-model="form.name" name="name" type="text" maxlength="200" required autocomplete="off" />
    </label>
    <label class="field">
      Organisation
      <input v-model="form.organisation" name="organisation" type="text" maxlength="200" autocomplete="off" />
    </label>
    <label class="field">
      Job title
      <input v-model="form.job_title" name="job_title" type="text" maxlength="200" autocomplete="off" />
    </label>
    <fieldset class="field-wide detail-rows">
      <legend>Emails, phones, addresses and web addresses</legend>
      <div v-for="(d, i) in form.details" :key="d.key" class="detail-row">
        <select v-model="d.kind" name="detail-kind" :aria-label="`Kind of detail ${i + 1}`">
          <option v-for="k in DETAIL_KINDS" :key="k" :value="k">{{ DETAIL_NAMES[k] }}</option>
        </select>
        <input v-model="d.label" name="detail-label" type="text" maxlength="40" placeholder="work, home…" autocomplete="off" :aria-label="`Label of detail ${i + 1}`" />
        <textarea v-if="d.kind === 'address'" v-model="d.value" name="detail-value" rows="3" maxlength="500" :aria-label="`Value of detail ${i + 1}`" />
        <input v-else v-model="d.value" name="detail-value" :type="INPUT_TYPES[d.kind]" maxlength="2000" autocomplete="off" :aria-label="`Value of detail ${i + 1}`" />
        <button type="button" class="button-ghost detail-remove" :aria-label="`Remove detail ${i + 1}`" @click="form.details.splice(i, 1)">Remove</button>
      </div>
      <button type="button" class="button-secondary detail-add" :disabled="form.details.length >= MAX_DETAILS" @click="form.details.push(row('email'))">
        Add a detail
      </button>
    </fieldset>
    <label class="field field-wide">
      Notes
      <textarea v-model="form.notes" name="notes" rows="4" maxlength="10000"></textarea>
    </label>
    <label class="field field-wide">
      Tags
      <input v-model="form.tags" name="tags" type="text" autocomplete="off" placeholder="comma, separated" />
    </label>
    <label v-if="!contact" class="field">
      Belongs to
      <select v-model="form.projectId" name="project">
        <option :value="null">Personal (only me)</option>
        <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
      </select>
    </label>
    <div class="actions">
      <button type="submit" class="button-primary">{{ contact ? 'Save' : 'Add contact' }}</button>
      <button type="button" class="button-secondary contact-cancel" @click="emit('cancel')">Cancel</button>
    </div>
  </form>
</template>
