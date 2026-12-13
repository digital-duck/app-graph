<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  CONTACT_KINDS,
  CONTACT_KIND_NAMES,
  createContact,
  deleteContact,
  listContactTags,
  listContacts,
  updateContact,
  type Contact,
  type ContactInput,
  type ContactKind,
} from '../contactsApi'
import { ApiError } from '../http'
import { listProjects, type Project } from '../projectsApi'
import ContactForm from '../components/ContactForm.vue'
import ContactItem from '../components/ContactItem.vue'

const PAGE_SIZE = 20

const projects = ref<Project[]>([])
const tags = ref<string[]>([])
const contacts = ref<Contact[]>([])
const total = ref(0)
const offset = ref(0)
const loading = ref(false)
const error = ref('')
const formError = ref('')
const adding = ref(false)
const editing = ref<Contact | null>(null)

const q = ref('')
const kind = ref<ContactKind | ''>('')
const organisation = ref('')
const scope = ref<'' | 'personal' | number>('')
const tag = ref('')

let latestRequest = 0

const formOpen = computed(() => adding.value || editing.value !== null)
const writableProjects = computed(() => projects.value.filter((project) => project.role !== 'viewer'))
const hasPrevious = computed(() => offset.value > 0)
const hasNext = computed(() => offset.value + PAGE_SIZE < total.value)
const countText = computed(() =>
  total.value === 0
    ? '0 contacts'
    : `${offset.value + 1}–${offset.value + contacts.value.length} of ${total.value}`,
)

async function run(): Promise<void> {
  const request = ++latestRequest
  loading.value = true
  error.value = ''
  try {
    const page = await listContacts({
      q: q.value,
      kind: kind.value,
      tag: tag.value,
      organisation: organisation.value,
      personal: scope.value === 'personal',
      projectId: typeof scope.value === 'number' ? scope.value : null,
      limit: PAGE_SIZE,
      offset: offset.value,
    })
    if (request !== latestRequest) return
    contacts.value = page.items
    total.value = page.total
  } catch {
    if (request !== latestRequest) return
    error.value = 'Could not load contacts. Is the backend running?'
  } finally {
    if (request === latestRequest) loading.value = false
  }
}

async function loadTags(): Promise<void> {
  try {
    tags.value = await listContactTags()
  } catch {
    // the tag filter is optional; the list still works without it
  }
}

function search(): void {
  offset.value = 0
  void run()
}

function page(step: number): void {
  offset.value = Math.max(0, offset.value + step * PAGE_SIZE)
  void run()
}

function openNew(): void {
  formError.value = ''
  editing.value = null
  adding.value = true
}

function openEdit(contact: Contact): void {
  formError.value = ''
  adding.value = false
  editing.value = contact
}

function closeForm(): void {
  adding.value = false
  editing.value = null
  formError.value = ''
}

async function save(input: ContactInput): Promise<void> {
  formError.value = ''
  try {
    if (editing.value) await updateContact(editing.value.id, input)
    else await createContact(input)
  } catch (failure) {
    formError.value =
      failure instanceof ApiError && failure.status === 422
        ? 'Could not save the contact. Check the emails, phone numbers and web addresses.'
        : 'Could not save the contact.'
    return
  }
  closeForm()
  await Promise.all([run(), loadTags()])
}

async function remove(contact: Contact): Promise<void> {
  error.value = ''
  try {
    await deleteContact(contact.id)
  } catch {
    error.value = 'Could not delete the contact.'
    return
  }
  if (contacts.value.length === 1 && offset.value > 0) {
    offset.value = Math.max(0, offset.value - PAGE_SIZE)
  }
  await run()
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
      <button v-if="!formOpen" type="button" class="button-primary contact-new" @click="openNew">
        <span class="btn-icon" aria-hidden="true">+</span><span class="btn-label">New contact</span>
      </button>
    </header>

    <section v-if="formOpen" class="panel contact-editor">
      <p v-if="formError" class="page-error" role="alert">{{ formError }}</p>
      <ContactForm
        :key="editing?.id ?? 'new'"
        :contact="editing"
        :projects="writableProjects"
        @save="save"
        @cancel="closeForm"
      />
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent="search">
        <div class="search-row">
          <label class="field search-words">
            Words
            <input v-model="q" name="q" />
          </label>
          <label class="field search-organization">
            Organization
            <input v-model="organisation" name="organisation" />
          </label>
        </div>
        <button type="submit" class="button-primary search-button">
          <span class="btn-icon" aria-hidden="true">🔍</span><span class="btn-label">Search</span>
        </button>
        <div class="filter-row">
          <label class="field">
            Kind
            <select v-model="kind" name="kind">
              <option value="">Anyone</option>
              <option v-for="option in CONTACT_KINDS" :key="option" :value="option">
                {{ CONTACT_KIND_NAMES[option] }}
              </option>
            </select>
          </label>
          <label class="field">
            Where
            <select v-model="scope" name="scope">
              <option value="">Everywhere</option>
              <option value="personal">Personal</option>
              <option v-for="project in projects" :key="project.id" :value="project.id">
                {{ project.name }}
              </option>
            </select>
          </label>
          <label v-if="tags.length > 0" class="field">
            Tag
            <select v-model="tag" name="tag">
              <option value="">Any tag</option>
              <option v-for="option in tags" :key="option" :value="option">{{ option }}</option>
            </select>
          </label>
        </div>
      </form>
    </section>

    <section class="panel contact-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="muted">Loading…</p>
      <template v-else>
        <p class="muted contact-count">{{ countText }}</p>
        <p v-if="contacts.length === 0" class="empty">No contacts found.</p>
        <ul v-else class="rows">
          <ContactItem
            v-for="contact in contacts"
            :key="contact.id"
            :contact="contact"
            @edit="openEdit"
            @remove="remove"
          />
        </ul>
        <div v-if="total > PAGE_SIZE" class="actions">
          <button type="button" class="button-secondary contact-prev" :disabled="!hasPrevious" @click="page(-1)">
            Previous
          </button>
          <button type="button" class="button-secondary contact-next" :disabled="!hasNext" @click="page(1)">
            Next
          </button>
        </div>
      </template>
    </section>
  </main>
</template>