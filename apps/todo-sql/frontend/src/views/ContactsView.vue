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
const contacts = ref<Contact[]>([]);
const total = ref(0);
const tags = ref<string[]>([]);
const loading = ref(false);
const error = ref('');
const offset = ref(0);
const adding = ref(false);
const editing = ref<Contact | null>(null);

const q = ref('');
const kind = ref<ContactKind | ''>('');
const organisation = ref('');
const scope = ref<'' | 'personal' | number>('');
const tag = ref('');

const showEditor = computed(() => adding.value || editing.value !== null);
const writableProjects = computed(() => projects.value.filter((project) => project.role !== 'viewer'));
const countText = computed(() =>
  total.value === 0
    ? '0 contacts'
    : `${offset.value + 1}–${offset.value + contacts.value.length} of ${total.value}`,
);

// a slower, older response must not overwrite a newer one
let latestRun = 0;

async function run(): Promise<void> {
  latestRun += 1;
  const thisRun = latestRun;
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
    if (thisRun !== latestRun) return;
    contacts.value = page.items;
    total.value = page.total;
  } catch {
    if (thisRun !== latestRun) return;
    error.value = 'Could not load contacts. Is the backend running?';
  } finally {
    if (thisRun === latestRun) loading.value = false;
  }
}

async function loadTags(): Promise<void> {
  try {
    tags.value = await listContactTags();
  } catch {
    tags.value = [];
  }
}

function search(): void {
  offset.value = 0;
  void run();
}

function startAdding(): void {
  editing.value = null;
  adding.value = true;
}

function startEditing(contact: Contact): void {
  adding.value = false;
  editing.value = contact;
}

function closeEditor(): void {
  adding.value = false;
  editing.value = null;
}

async function save(input: ContactInput): Promise<void> {
  error.value = '';
  try {
    if (editing.value) await updateContact(editing.value.id, input);
    else await createContact(input);
  } catch (e) {
    error.value =
      e instanceof ApiError && e.status === 422
        ? 'Could not save the contact. Check the emails, phone numbers and web addresses.'
        : 'Could not save the contact.';
    return;
  }
  closeEditor();
  await Promise.all([run(), loadTags()]);
}

async function remove(contact: Contact): Promise<void> {
  error.value = '';
  try {
    await deleteContact(contact.id);
  } catch {
    error.value = 'Could not delete the contact.';
    return;
  }
  if (offset.value > 0 && contacts.value.length === 1) {
    offset.value = Math.max(0, offset.value - PAGE_SIZE);
  }
  await run();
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
    projects.value = [];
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
      <ContactForm
        :key="editing?.id ?? 'new'"
        :contact="editing"
        :projects="writableProjects"
        @save="save"
        @cancel="closeEditor"
      />
    </section>

    <form class="field-form search-form" role="search" @submit.prevent="search">
      <label class="field">
        Words
        <input v-model="q" name="q" />
      </label>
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
        Organisation
        <input v-model="organisation" name="organisation" />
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
      <button type="submit" class="button-primary">
        <span class="btn-icon" aria-hidden="true">🔍</span><span class="btn-label">Search</span>
      </button>
    </form>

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