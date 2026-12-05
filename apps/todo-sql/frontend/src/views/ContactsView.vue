<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import ContactForm from '../components/ContactForm.vue'
import ContactItem from '../components/ContactItem.vue'
import { CONTACT_KINDS, CONTACT_KIND_NAMES, createContact, deleteContact, listContactTags, listContacts, updateContact } from '../contactsApi'
import type { Contact, ContactInput } from '../contactsApi'
import { ApiError } from '../http'
import { listProjects } from '../projectsApi'
import type { Project } from '../projectsApi'

const PAGE = 20

// scope: '' every note I can see, 'personal' mine alone, otherwise a project id
const filters = reactive({ q: '', kind: '' as '' | (typeof CONTACT_KINDS)[number], tag: '', organisation: '', scope: '' as '' | 'personal' | number })
const projects = ref<Project[]>([])
const tags = ref<string[]>([])
const contacts = ref<Contact[]>([])
const total = ref<number>(0)
const offset = ref<number>(0)
const loading = ref<boolean>(true)
const error = ref<string>('')
const adding = ref<boolean>(false)
const editing = ref<Contact | null>(null)

const writable = computed(() => projects.value.filter((p) => p.role !== 'viewer'))
const lastPage = computed(() => offset.value + PAGE >= total.value)
const shown = computed(() => (total.value === 0 ? '0 contacts' : `${offset.value + 1}–${offset.value + contacts.value.length} of ${total.value}`))

async function run() {
  loading.value = true
  try {
    const page = await listContacts({
      q: filters.q,
      kind: filters.kind,
      tag: filters.tag,
      organisation: filters.organisation,
      personal: filters.scope === 'personal',
      projectId: typeof filters.scope === 'number' ? filters.scope : null,
      limit: PAGE,
      offset: offset.value,
    })
    contacts.value = page.items
    total.value = page.total
    error.value = ''
  } catch {
    error.value = 'Could not load contacts. Is the backend running?'
  }
  loading.value = false
}

async function loadTags() {
  try {
    tags.value = await listContactTags()
  } catch {
    tags.value = []
  }
}

function submit() {
  offset.value = 0
  void run()
}

function turn(by: number) {
  offset.value = Math.max(0, offset.value + by * PAGE)
  void run()
}

async function save(input: ContactInput) {
  try {
    if (editing.value) await updateContact(editing.value.id, input)
    else await createContact(input)
  } catch (failure) {
    error.value =
      failure instanceof ApiError && failure.status === 422
        ? 'Could not save the contact. Check the emails, phone numbers and web addresses.'
        : 'Could not save the contact.'
    return
  }
  adding.value = false
  editing.value = null
  await Promise.all([run(), loadTags()])
}

async function remove(contact: Contact) {
  try {
    await deleteContact(contact.id)
  } catch {
    error.value = 'Could not delete the contact.'
    return
  }
  if (contacts.value.length === 1 && offset.value > 0) offset.value -= PAGE
  await Promise.all([run(), loadTags()])
}

function edit(contact: Contact) {
  adding.value = false
  editing.value = contact
}

function startAdding() {
  editing.value = null
  adding.value = true
}

function cancel() {
  adding.value = false
  editing.value = null
}

onMounted(async () => {
  try {
    projects.value = await listProjects()
  } catch {
    projects.value = []
  }
  await Promise.all([run(), loadTags()])
})
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Contacts</h1>
      <button v-if="!adding && !editing" type="button" class="button-primary contact-new" @click="startAdding">New contact</button>
    </header>

    <section v-if="adding || editing" class="panel contact-editor">
      <ContactForm :key="editing?.id ?? 'new'" :contact="editing" :projects="writable" @save="save" @cancel="cancel" />
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent="submit">
        <label class="field field-wide">
          Words
          <input v-model="filters.q" name="q" type="text" maxlength="200" autocomplete="off" placeholder="Name, organisation, email, phone, notes" />
        </label>
        <label class="field">
          Kind
          <select v-model="filters.kind" name="kind">
            <option value="">Anyone</option>
            <option v-for="k in CONTACT_KINDS" :key="k" :value="k">{{ CONTACT_KIND_NAMES[k] }}</option>
          </select>
        </label>
        <label class="field">
          Organisation
          <input v-model="filters.organisation" name="organisation" type="text" maxlength="200" autocomplete="off" />
        </label>
        <label class="field">
          Where
          <select v-model="filters.scope" name="scope">
            <option value="">Everywhere</option>
            <option value="personal">Personal</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </label>
        <label v-if="tags.length > 0" class="field">
          Tag
          <select v-model="filters.tag" name="tag">
            <option value="">Any tag</option>
            <option v-for="t in tags" :key="t" :value="t">{{ t }}</option>
          </select>
        </label>
        <div class="actions">
          <button type="submit" class="button-primary">Search</button>
        </div>
      </form>
    </section>

    <section class="panel contact-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="muted">Loading…</p>
      <template v-else>
        <p class="muted contact-count">{{ shown }}</p>
        <p v-if="contacts.length === 0" class="empty">No contacts found.</p>
        <ul v-else class="rows">
          <ContactItem v-for="c in contacts" :key="c.id" :contact="c" @edit="edit" @remove="remove" />
        </ul>
        <div v-if="total > PAGE" class="actions">
          <button type="button" class="button-secondary contact-prev" :disabled="offset === 0" @click="turn(-1)">Previous</button>
          <button type="button" class="button-secondary contact-next" :disabled="lastPage" @click="turn(1)">Next</button>
        </div>
      </template>
    </section>
  </main>
</template>
