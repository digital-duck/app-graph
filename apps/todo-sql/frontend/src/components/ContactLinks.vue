<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { detailLink } from '../contactsApi'
import { addLink, listLinks, removeLink } from '../linksApi'
import type { LinkList } from '../linksApi'

const props = defineProps<{ path: string }>()
const emit = defineEmits<{ (e: 'changed'): void }>()

const links = ref<LinkList | null>(null)
const loading = ref(false)
const error = ref('')
const picked = ref<number | null>(null)

const canAdd = computed(() => !!links.value && links.value.can_link && links.value.candidates.length > 0)

function label(name: string, organisation: string): string {
  return organisation ? `${name} (${organisation})` : name
}

async function load(): Promise<void> {
  const path = props.path
  links.value = null
  error.value = ''
  picked.value = null
  loading.value = true
  try {
    const result = await listLinks(path)
    if (path !== props.path) return
    links.value = result
  } catch {
    if (path !== props.path) return
    error.value = 'Could not load the contacts.'
  } finally {
    if (path === props.path) loading.value = false
  }
}

async function link(): Promise<void> {
  if (picked.value === null) return
  const path = props.path
  error.value = ''
  try {
    const result = await addLink(path, picked.value)
    if (path !== props.path) return
    links.value = result
    picked.value = null
    emit('changed')
  } catch {
    if (path !== props.path) return
    error.value = 'Could not link the contact.'
  }
}

async function unlink(id: number): Promise<void> {
  const path = props.path
  error.value = ''
  try {
    await removeLink(path, id)
    if (path !== props.path) return
    emit('changed')
    await load()
  } catch {
    if (path !== props.path) return
    error.value = 'Could not unlink the contact.'
  }
}

onMounted(load)
watch(() => props.path, load)
</script>

<template>
  <section class="contact-links">
    <h3 class="editor-heading">Contacts</h3>
    <p v-if="error" class="page-error link-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <template v-else-if="links">
      <p v-if="links.items.length === 0" class="muted link-empty">No contacts linked.</p>
      <ul v-else class="link-list">
        <li v-for="contact in links.items" :key="contact.id" class="linked-contact">
          <span class="contact-name">{{ contact.name }}</span>
          <span v-if="contact.organisation" class="muted linked-organisation">{{ contact.organisation }}</span>
          <a
            v-if="contact.email"
            class="linked-email"
            :href="detailLink({ kind: 'email', label: '', value: contact.email }) ?? undefined"
          >{{ contact.email }}</a>
          <a
            v-if="contact.phone"
            class="linked-phone"
            :href="detailLink({ kind: 'phone', label: '', value: contact.phone }) ?? undefined"
          >{{ contact.phone }}</a>
          <button
            v-if="links.can_link"
            type="button"
            class="button-ghost link-remove"
            :aria-label="`Unlink ${contact.name}`"
            @click="unlink(contact.id)"
          >Unlink</button>
        </li>
      </ul>
      <div v-if="canAdd" class="inline-form">
        <select v-model="picked" name="contact" aria-label="Link a contact">
          <option :value="null">Choose a contact</option>
          <option v-for="candidate in links.candidates" :key="candidate.id" :value="candidate.id">
            {{ label(candidate.name, candidate.organisation) }}
          </option>
        </select>
        <button
          type="button"
          class="button-secondary link-add"
          :disabled="picked === null"
          @click="link"
        >Link</button>
      </div>
    </template>
  </section>
</template>