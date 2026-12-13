<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { detailLink } from '../contactsApi';
import { addLink, listLinks, removeLink } from '../linksApi';
import type { ContactRef, LinkList } from '../linksApi';

const props = defineProps<{ path: string }>();
const emit = defineEmits<{ (e: 'changed'): void }>();

const links = ref<LinkList | null>(null);
const loading = ref(false);
const error = ref('');
const picked = ref<number | null>(null);

let latestLoad = 0;

const items = computed<ContactRef[]>(() => links.value?.items ?? []);
const candidates = computed<ContactRef[]>(() => links.value?.candidates ?? []);

function candidateLabel(contact: ContactRef): string {
  return contact.organisation ? `${contact.name} (${contact.organisation})` : contact.name;
}

function emailHref(contact: ContactRef): string | null {
  return contact.email ? detailLink({ kind: 'email', label: '', value: contact.email }) : null;
}

function phoneHref(contact: ContactRef): string | null {
  return contact.phone ? detailLink({ kind: 'phone', label: '', value: contact.phone }) : null;
}

async function load(clearFirst: boolean): Promise<void> {
  const requested = props.path;
  const ticket = ++latestLoad;
  error.value = '';
  if (clearFirst) {
    links.value = null;
    picked.value = null;
    loading.value = true;
  }
  try {
    const result = await listLinks(requested);
    if (ticket !== latestLoad) return;
    links.value = result;
  } catch {
    if (ticket !== latestLoad) return;
    error.value = 'Could not load the contacts.';
  } finally {
    if (ticket === latestLoad) loading.value = false;
  }
}

async function link(): Promise<void> {
  if (picked.value === null) return;
  const requested = props.path;
  error.value = '';
  try {
    const result = await addLink(requested, picked.value);
    if (requested !== props.path) return;
    links.value = result;
    picked.value = null;
    emit('changed');
  } catch {
    error.value = 'Could not link the contact.';
  }
}

async function unlink(contact: ContactRef): Promise<void> {
  const requested = props.path;
  error.value = '';
  try {
    await removeLink(requested, contact.id);
  } catch {
    error.value = 'Could not unlink the contact.';
    return;
  }
  if (requested !== props.path) return;
  emit('changed');
  await load(false);
}

onMounted(() => load(true));
watch(() => props.path, () => load(true));
</script>

<template>
  <section class="contact-links">
    <h3 class="editor-heading">Contacts</h3>
    <p v-if="error" class="page-error link-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <template v-else-if="links">
      <p v-if="items.length === 0" class="muted link-empty">No contacts linked.</p>
      <ul v-else class="link-list">
        <li v-for="contact in items" :key="contact.id" class="linked-contact">
          <span class="contact-name">{{ contact.name }}</span>
          <span v-if="contact.organisation" class="muted linked-organisation">{{ contact.organisation }}</span>
          <a v-if="contact.email && emailHref(contact)" class="linked-email" :href="emailHref(contact) ?? undefined">{{ contact.email }}</a>
          <a v-if="contact.phone && phoneHref(contact)" class="linked-phone" :href="phoneHref(contact) ?? undefined">{{ contact.phone }}</a>
          <button
            v-if="links.can_link"
            type="button"
            class="button-ghost link-remove"
            :aria-label="`Unlink ${contact.name}`"
            @click="unlink(contact)"
          >
            Unlink
          </button>
        </li>
      </ul>
      <div v-if="links.can_link && candidates.length > 0" class="inline-form">
        <select v-model="picked" name="contact" aria-label="Link a contact">
          <option :value="null">Choose a contact</option>
          <option v-for="candidate in candidates" :key="candidate.id" :value="candidate.id">
            {{ candidateLabel(candidate) }}
          </option>
        </select>
        <button type="button" class="button-secondary link-add" :disabled="picked === null" @click="link">Link</button>
      </div>
    </template>
  </section>
</template>