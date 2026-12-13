<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { deleteUser, listUsers, register, restoreUser, updateUser } from '../authApi'
import type { User, UserChange } from '../authApi'
import { ApiError } from '../http'

const users = ref<User[]>([])
const error = ref('')
const adding = ref(false)
const newEmail = ref('')
const newPassword = ref('')
const query = ref('')
const statusFilter = ref<'' | 'active' | 'deleted'>('')
const adminFilter = ref<'' | 'admin' | 'user'>('')
const editingId = ref<number | null>(null)
const editEmail = ref('')
const editPassword = ref('')
const editAdmin = ref(false)
const pendingDeleteId = ref<number | null>(null)

const visibleUsers = computed(() => {
  const words = query.value.toLowerCase().split(/\s+/).filter(Boolean)
  return users.value.filter((user) => {
    const email = user.email.toLowerCase()
    if (!words.every((word) => email.includes(word))) return false
    if (statusFilter.value === 'active' && user.deleted) return false
    if (statusFilter.value === 'deleted' && !user.deleted) return false
    if (adminFilter.value === 'admin' && !user.is_admin) return false
    if (adminFilter.value === 'user' && user.is_admin) return false
    return true
  })
})

const countLabel = computed(() =>
  visibleUsers.value.length === 1 ? '1 account' : `${visibleUsers.value.length} accounts`,
)

const canAdd = computed(() => newEmail.value !== '' && newPassword.value !== '')

function describeError(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 403) return 'Only an admin can manage accounts.'
    if (e.status === 404) return 'That account no longer exists.'
    if (e.status === 409)
      return 'That email is already registered, or the change is not allowed: your own account and the last admin stay.'
    if (e.status === 422) return 'Enter a valid email and a password of 8 to 72 characters.'
  }
  return 'Could not reach the server.'
}

function replaceUser(updated: User) {
  users.value = users.value.map((user) => (user.id === updated.id ? updated : user))
}

async function load() {
  try {
    users.value = await listUsers()
    error.value = ''
  } catch (e) {
    error.value = describeError(e)
  }
}

function closeAdd() {
  adding.value = false
  newEmail.value = ''
  newPassword.value = ''
}

async function add() {
  if (!canAdd.value) return
  try {
    const created = await register(newEmail.value, newPassword.value)
    users.value = [...users.value, created]
    error.value = ''
    closeAdd()
  } catch (e) {
    error.value = describeError(e)
  }
}

function startEdit(user: User) {
  pendingDeleteId.value = null
  editingId.value = user.id
  editEmail.value = user.email
  editPassword.value = ''
  editAdmin.value = user.is_admin
}

function cancelEdit() {
  editingId.value = null
}

async function save(user: User) {
  const change: UserChange = {}
  const email = editEmail.value.trim().toLowerCase()
  if (email !== user.email.trim().toLowerCase()) change.email = email
  if (editPassword.value !== '') change.password = editPassword.value
  if (editAdmin.value !== user.is_admin) change.is_admin = editAdmin.value
  if (Object.keys(change).length === 0) {
    cancelEdit()
    return
  }
  try {
    replaceUser(await updateUser(user.id, change))
    error.value = ''
    cancelEdit()
  } catch (e) {
    error.value = describeError(e)
  }
}

async function removeUser(user: User) {
  if (pendingDeleteId.value !== user.id) {
    pendingDeleteId.value = user.id
    return
  }
  try {
    replaceUser(await deleteUser(user.id))
    error.value = ''
  } catch (e) {
    error.value = describeError(e)
  }
  pendingDeleteId.value = null
}

async function restore(user: User) {
  try {
    replaceUser(await restoreUser(user.id))
    error.value = ''
  } catch (e) {
    error.value = describeError(e)
  }
}

onMounted(load)
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Users</h1>
      <button v-if="!adding" type="button" class="button-primary user-new" @click="adding = true">
        New user
      </button>
    </header>

    <section v-if="adding" class="panel user-editor">
      <form class="field-form user-add" @submit.prevent="add">
        <label class="field">
          Email
          <input v-model="newEmail" name="email" type="email" required />
        </label>
        <label class="field">
          Password
          <input v-model="newPassword" name="password" type="password" minlength="8" required />
        </label>
        <button type="submit" class="button-primary" :disabled="!canAdd">Add account</button>
        <button type="button" class="button-secondary user-add-cancel" @click="closeAdd">
          Cancel
        </button>
      </form>
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent>
        <div class="search-row">
          <label class="field search-words">
            Words
            <input v-model="query" name="q" type="search" />
          </label>
          <button type="submit" class="button-primary search-button">
            <span class="btn-icon" aria-hidden="true">🔍</span><span class="btn-label">Search</span>
          </button>
        </div>
        <div class="filter-row">
          <label class="field">
            Account
            <select v-model="statusFilter" name="status">
              <option value="">Any account</option>
              <option value="active">Active</option>
              <option value="deleted">Deleted</option>
            </select>
          </label>
          <label class="field">
            Role
            <select v-model="adminFilter" name="admin">
              <option value="">Any role</option>
              <option value="admin">Admin</option>
              <option value="user">User</option>
            </select>
          </label>
        </div>
      </form>
    </section>

    <section class="panel user-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p class="muted user-count">{{ countLabel }}</p>
      <ul class="rows">
        <li
          v-for="user in visibleUsers"
          :key="user.id"
          class="row"
          :class="{ 'user-deleted': user.deleted }"
        >
          <form
            v-if="editingId === user.id"
            class="field-form user-edit"
            @submit.prevent="save(user)"
          >
            <label class="field">
              Email
              <input v-model="editEmail" name="email" type="email" required />
            </label>
            <label class="field">
              New password (leave blank to keep)
              <input v-model="editPassword" name="password" type="password" minlength="8" />
            </label>
            <label class="field search-mine">
              <input v-model="editAdmin" name="is_admin" type="checkbox" />
              Admin
            </label>
            <button type="submit" class="button-primary user-save">Save</button>
            <button type="button" class="button-secondary user-cancel" @click="cancelEdit">
              Cancel
            </button>
          </form>
          <template v-else>
            <div class="row-main">
              <span>{{ user.email }}</span>
              <span v-if="user.is_admin" class="badge">admin</span>
              <span v-if="user.deleted" class="badge user-deleted-badge">deleted</span>
            </div>
            <div class="actions">
              <template v-if="!user.deleted">
                <button
                  type="button"
                  class="button-secondary user-edit-button"
                  :aria-label="`Edit ${user.email}`"
                  @click="startEdit(user)"
                >
                  Edit
                </button>
                <button
                  type="button"
                  class="button-ghost user-delete"
                  :aria-label="`Delete ${user.email}`"
                  @click="removeUser(user)"
                >
                  {{ pendingDeleteId === user.id ? 'Confirm delete' : 'Delete' }}
                </button>
                <button
                  v-if="pendingDeleteId === user.id"
                  type="button"
                  class="button-ghost user-keep"
                  @click="pendingDeleteId = null"
                >
                  Keep
                </button>
              </template>
              <button
                v-else
                type="button"
                class="button-secondary user-restore"
                :aria-label="`Restore ${user.email}`"
                @click="restore(user)"
              >
                Restore
              </button>
            </div>
          </template>
        </li>
      </ul>
    </section>
  </main>
</template>