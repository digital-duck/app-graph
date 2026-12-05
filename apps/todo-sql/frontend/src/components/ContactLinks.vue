<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { detailLink } from '../contactsApi'
import { addLink, listLinks, removeLink } from '../linksApi'
import type { LinkList } from '../linksApi'

const props = defineProps<{
  // the address of the links: taskContacts(...) or noteContacts(...)
  path: string
}>()

const emit = defineEmits<{
  changed: []
}>()

const links = ref<LinkList | null>(null)
const picked = ref<number | null>(null)
const loading = ref<boolean>(true)
const error = ref<string>('')

async function load() {
  const path = props.path
  try {
    const list = await listLinks(path)
    if (path !== props.path) return
    links.value = list
    error.value = ''
  } catch {
    if (path !== props.path) return
    error.value = 'Could not load the contacts.'
  }
  loading.value = false
}

onMounted(load)
watch(
  () => props.path,
  () => {
    links.value = null
    picked.value = null
    loading.value = true
    void load()
  },
)

async function onLink() {
  if (picked.value === null) return
  try {
    links.value = await addLink(props.path, picked.value)
    picked.value = null
    error.value = ''
    emit('changed')
  } catch {
    error.value = 'Could not link the contact.'
  }
}

async function onUnlink(id: number) {
  try {
    await removeLink(props.path, id)
    emit('changed')
  } catch {
    error.value = 'Could not unlink the contact.'
    return
  }
  await load() // the one removed becomes a candidate again
}
</script>

<template>
  <section class="contact-links">
    <h3 class="editor-heading">Contacts</h3>
    <p v-if="error" class="page-error link-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Loading…</p>
    <template v-else-if="links">
      <p v-if="links.items.length === 0" class="muted link-empty">No contacts linked.</p>
      <ul v-else class="link-list">
        <li v-for="c in links.items" :key="c.id" class="linked-contact">
          <span class="contact-name">{{ c.name }}</span>
          <span v-if="c.organisation" class="muted linked-organisation">{{ c.organisation }}</span>
          <a v-if="c.email" class="linked-email" :href="detailLink({ kind: 'email', label: '', value: c.email })!">{{ c.email }}</a>
          <a v-if="c.phone" class="linked-phone" :href="detailLink({ kind: 'phone', label: '', value: c.phone })!">{{ c.phone }}</a>
          <button v-if="links.can_link" type="button" class="button-ghost link-remove" :aria-label="`Unlink ${c.name}`" @click="onUnlink(c.id)">
            Unlink
          </button>
        </li>
      </ul>
      <div v-if="links.can_link && links.candidates.length > 0" class="inline-form">
        <select v-model="picked" name="contact" aria-label="Link a contact">
          <option :value="null">Choose a contact</option>
          <option v-for="c in links.candidates" :key="c.id" :value="c.id">{{ c.organisation ? `${c.name} (${c.organisation})` : c.name }}</option>
        </select>
        <button type="button" class="button-secondary link-add" :disabled="picked === null" @click="onLink">Link</button>
      </div>
    </template>
  </section>
</template>
