<script setup lang="ts">
import { computed, ref } from 'vue';
import { CONTACT_KINDS, CONTACT_KIND_NAMES, DETAIL_KINDS, DETAIL_NAMES } from '../contactsApi';
import type { Contact, ContactInput, ContactKind, DetailKind } from '../contactsApi';
import type { Project } from '../projectsApi';

interface DetailRow {
  key: number;
  kind: DetailKind;
  label: string;
  value: string;
}

const MAX_DETAILS = 20;

const props = defineProps<{ contact?: Contact | null; projects: Project[] }>();
const emit = defineEmits<{
  save: [input: ContactInput];
  cancel: [];
}>();

let nextKey = 0;

function newRow(kind: DetailKind = 'email', label = '', value = ''): DetailRow {
  nextKey += 1;
  return { key: nextKey, kind, label, value };
}

const kind = ref<ContactKind>(props.contact?.kind ?? 'person');
const name = ref(props.contact?.name ?? '');
const organisation = ref(props.contact?.organisation ?? '');
const jobTitle = ref(props.contact?.job_title ?? '');
const notes = ref(props.contact?.notes ?? '');
const tags = ref(props.contact ? props.contact.tags.join(', ') : '');
const projectId = ref<number | null>(null);
const rows = ref<DetailRow[]>(
  props.contact
    ? props.contact.details.map((d) => newRow(d.kind, d.label, d.value))
    : [newRow()],
);

const isEditing = computed(() => !!props.contact);
const canAddRow = computed(() => rows.value.length < MAX_DETAILS);

function inputType(detailKind: DetailKind): 'email' | 'tel' | 'url' {
  if (detailKind === 'phone') return 'tel';
  if (detailKind === 'url') return 'url';
  return 'email';
}

function addRow(): void {
  if (!canAddRow.value) return;
  rows.value.push(newRow());
}

function removeRow(key: number): void {
  rows.value = rows.value.filter((row) => row.key !== key);
}

function submit(): void {
  const trimmedName = name.value.trim();
  if (!trimmedName) return;
  emit('save', {
    name: trimmedName,
    kind: kind.value,
    organisation: organisation.value.trim(),
    job_title: jobTitle.value.trim(),
    notes: notes.value,
    details: rows.value
      .map((row) => ({ kind: row.kind, label: row.label.trim(), value: row.value.trim() }))
      .filter((detail) => detail.value !== ''),
    tags: tags.value
      .split(',')
      .map((tag) => tag.trim())
      .filter((tag) => tag !== ''),
    projectId: projectId.value,
  });
}
</script>

<template>
  <form class="field-form contact-form" @submit.prevent="submit">
    <label class="field">
      Kind
      <select v-model="kind" name="kind">
        <option v-for="option in CONTACT_KINDS" :key="option" :value="option">
          {{ CONTACT_KIND_NAMES[option] }}
        </option>
      </select>
    </label>
    <label class="field">
      Name
      <input v-model="name" name="name" required maxlength="200" />
    </label>
    <label class="field">
      Organisation
      <input v-model="organisation" name="organisation" />
    </label>
    <label class="field">
      Job title
      <input v-model="jobTitle" name="job_title" />
    </label>
    <label class="field field-wide">
      Notes
      <textarea v-model="notes" name="notes" rows="4"></textarea>
    </label>
    <label class="field">
      Tags
      <input v-model="tags" name="tags" placeholder="comma, separated" />
    </label>
    <label v-if="!isEditing" class="field">
      Belongs to
      <select v-model="projectId" name="project">
        <option :value="null">Personal (only me)</option>
        <option v-for="project in projects" :key="project.id" :value="project.id">
          {{ project.name }}
        </option>
      </select>
    </label>
    <fieldset class="field-wide detail-rows">
      <legend>Details</legend>
      <div v-for="row in rows" :key="row.key" class="detail-row">
        <select v-model="row.kind" name="detail-kind">
          <option v-for="option in DETAIL_KINDS" :key="option" :value="option">
            {{ DETAIL_NAMES[option] }}
          </option>
        </select>
        <input v-model="row.label" name="detail-label" maxlength="40" placeholder="work, home…" />
        <textarea
          v-if="row.kind === 'address'"
          v-model="row.value"
          name="detail-value"
          rows="3"
          maxlength="500"
        ></textarea>
        <input
          v-else
          v-model="row.value"
          name="detail-value"
          :type="inputType(row.kind)"
          maxlength="500"
        />
        <button type="button" class="button-ghost detail-remove" @click="removeRow(row.key)">Remove</button>
      </div>
      <button type="button" class="button-secondary detail-add" :disabled="!canAddRow" @click="addRow">
        Add a detail
      </button>
    </fieldset>
    <div class="actions">
      <button type="submit" class="button-primary">{{ isEditing ? 'Save' : 'Add contact' }}</button>
      <button type="button" class="button-secondary contact-cancel" @click="emit('cancel')">Cancel</button>
    </div>
  </form>
</template>