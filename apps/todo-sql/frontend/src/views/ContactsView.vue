<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import {
  CONTACT_KINDS,
  CONTACT_KIND_NAMES,
  createContact,
  deleteContact,
  listContactTags,
  listContacts,
  updateContact,
} from '../contactsApi';
import type { Contact, ContactInput, ContactKind } from '../contactsApi';
import { ApiError } from '../http';
import { listProjects } from '../projectsApi';
import type { Project } from '../projectsApi';
import ContactForm from '../components/ContactForm.vue';
import ContactItem from '../components/ContactItem.vue';

const PAGE_SIZE = 20;

const projects = ref<Project[]>([]);
const tags = ref<string[]>([]);
const contacts = ref<Contact[]>([]);
const total = ref(0);
const loading = ref(false);
const error = ref('');
const saveError = ref('');

const q = ref('');
const kind = ref<ContactKind | ''>('');
const organisation = ref('');
const scope = ref<string | number>('');
const tag = ref('');
const offset = ref(0);

const adding = ref(false);
const editing = ref<Contact | null>(null);

let latestRun = 0;

const showEditor = computed(() => adding.value || editing.value !== null);
const writableProjects = computed(() => projects.value.filter((project) => project.role !== 'viewer'));
const firstShown = computed(() => offset.value + 1);
const lastShown = computed(() => offset.value + contacts.value.length);

async function run(): Promise<void> {
  latestRun += 1;
  const current = latestRun;
  loading.value = true;
  error.value = '';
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
    });
    if (current !== latestRun) return;
    contacts.value = page.items;
    total.value = page.total;
  } catch {
    if (current !== latestRun) return;
    error.value = 'Could not load contacts. Is the backend running?';
  } finally {
    if (current === latestRun) loading.value = false;
  }
}

async function loadTags(): Promise<void> {
  try {
    tags.value = await listContactTags();
  } catch {
    // tags are only a filter aid; the page works without them
  }
}

function search(): void {
  offset.value = 0;
  void run();
}

function startAdding(): void {
  editing.value = null;
  saveError.value = '';
  adding.value = true;
}

function startEditing(contact: Contact): void {
  adding.value = false;
  saveError.value = '';
  editing.value = contact;
}

function closeEditor(): void {
  adding.value = false;
  editing.value = null;
  saveError.value = '';
}

async function save(input: ContactInput): Promise<void> {
  saveError.value = '';
  try {
    if (editing.value) await updateContact(editing.value.id, input);
    else await createContact(input);
  } catch (err) {
    saveError.value =
      err instanceof ApiError && err.status === 422
        ? 'Could not save the contact. Check the emails, phone numbers and web addresses.'
        : 'Could not save the contact.';
    return;
  }
  closeEditor();
  await Promise.all([run(), loadTags()]);
}

async function remove(contact: Contact): Promise<void> {
  try {
    await deleteContact(contact.id);
  } catch {
    error.value = 'Could not delete the contact.';
    return;
  }
  if (contacts.value.length === 1 && offset.value > 0) offset.value -= PAGE_SIZE;
  await Promise.all([run(), loadTags()]);
}

function previousPage(): void {
  offset.value = Math.max(0, offset.value - PAGE_SIZE);
  void run();
}

function nextPage(): void {
  offset.value += PAGE_SIZE;
  void run();
}

onMounted(async () => {
  try {
    projects.value = await listProjects();
  } catch {
    // the project pickers just stay empty
  }
  await Promise.all([run(), loadTags()]);
});
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Contacts</h1>
      <button v-if="!showEditor" type="button" class="button-primary contact-new" @click="startAdding">
        <span class="btn-icon" aria-hidden="true">+</span><span class="btn-label">New contact</span>
      </button>
    </header>

    <section v-if="showEditor" class="panel contact-editor">
      <p v-if="saveError" class="page-error" role="alert">{{ saveError }}</p>
      <ContactForm
        :key="editing?.id ?? 'new'"
        :contact="editing"
        :projects="writableProjects"
        @save="save"
        @cancel="closeEditor"
      />
    </section>

    <form class="field-form search-form" role="search" @submit.prevent="search">
      <div class="search-row">
        <label class="field search-words">
          <span>Words</span>
          <input v-model="q" name="q" type="search" />
        </label>
        <button type="submit" class="button-primary search-button">
          <span class="btn-icon" aria-hidden="true">🔍</span><span class="btn-label">Search</span>
        </button>
      </div>
      <div class="filter-row">
        <label class="field">
          <span>Kind</span>
          <select v-model="kind" name="kind">
            <option value="">Anyone</option>
            <option v-for="option in CONTACT_KINDS" :key="option" :value="option">
              {{ CONTACT_KIND_NAMES[option] }}
            </option>
          </select>
        </label>
        <label class="field">
          <span>Organisation</span>
          <input v-model="organisation" name="organisation" />
        </label>
        <label class="field">
          <span>Where</span>
          <select v-model="scope" name="scope">
            <option value="">Everywhere</option>
            <option value="personal">Personal</option>
            <option v-for="project in projects" :key="project.id" :value="project.id">
              {{ project.name }}
            </option>
          </select>
        </label>
        <label v-if="tags.length > 0" class="field">
          <span>Tag</span>
          <select v-model="tag" name="tag">
            <option value="">Any tag</option>
            <option v-for="option in tags" :key="option" :value="option">{{ option }}</option>
          </select>
        </label>
      </div>
    </form>

    <section class="panel contact-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="muted">Loading…</p>
      <template v-else>
        <p class="muted contact-count">
          {{ total === 0 ? '0 contacts' : `${firstShown}–${lastShown} of ${total}` }}
        </p>
        <p v-if="contacts.length === 0" class="empty">No contacts found.</p>
        <ul v-else class="rows">
          <ContactItem
            v-for="contact in contacts"
            :key="contact.id"
            :contact="contact"
            @edit="startEditing"
            @remove="remove"
          />
        </ul>
        <div v-if="total > PAGE_SIZE" class="actions">
          <button type="button" class="button-secondary contact-prev" :disabled="offset === 0" @click="previousPage">
            Previous
          </button>
          <button
            type="button"
            class="button-secondary contact-next"
            :disabled="offset + PAGE_SIZE >= total"
            @click="nextPage"
          >
            Next
          </button>
        </div>
      </template>
    </section>
  </main>
</template>