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

const words = ref('')
const status = ref<'' | 'active' | 'deleted'>('')
const role = ref<'' | 'admin' | 'user'>('')

const editingId = ref<number | null>(null)
const editEmail = ref('')
const editPassword = ref('')
const editAdmin = ref(false)
const confirmingId = ref<number | null>(null)

function describeError(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 403) return 'Only an admin can manage accounts.'
    if (e.status === 404) return 'That account no longer exists.'
    if (e.status === 409) {
      return 'That email is already registered, or the change is not allowed: your own account and the last admin stay.'
    }
    if (e.status === 422) return 'Enter a valid email and a password of 8 to 72 characters.'
  }
  return 'Could not reach the server.'
}

const filteredUsers = computed(() => {
  const terms = words.value.toLowerCase().split(/\s+/).filter(Boolean)
  return users.value.filter((user) => {
    const email = user.email.toLowerCase()
    if (!terms.every((term) => email.includes(term))) return false
    if (status.value === 'active' && user.deleted) return false
    if (status.value === 'deleted' && !user.deleted) return false
    if (role.value === 'admin' && !user.is_admin) return false
    if (role.value === 'user' && user.is_admin) return false
    return true
  })
})

const countLabel = computed(() => {
  const count = filteredUsers.value.length
  return count === 1 ? '1 account' : `${count} accounts`
})

const canAdd = computed(() => newEmail.value !== '' && newPassword.value !== '')

function replaceUser(updated: User) {
  users.value = users.value.map((user) => (user.id === updated.id ? updated : user))
}

function openAdd() {
  adding.value = true
}

function cancelAdd() {
  adding.value = false
  newEmail.value = ''
  newPassword.value = ''
}

async function addAccount() {
  error.value = ''
  try {
    const created = await register(newEmail.value, newPassword.value)
    users.value = [...users.value, created]
    cancelAdd()
  } catch (e) {
    error.value = describeError(e)
  }
}

function startEdit(user: User) {
  confirmingId.value = null
  editingId.value = user.id
  editEmail.value = user.email
  editPassword.value = ''
  editAdmin.value = user.is_admin
}

function cancelEdit() {
  editingId.value = null
}

async function saveEdit(user: User) {
  const change: UserChange = {}
  const email = editEmail.value.trim().toLowerCase()
  if (email !== user.email.trim().toLowerCase()) change.email = email
  if (editPassword.value !== '') change.password = editPassword.value
  if (editAdmin.value !== user.is_admin) change.is_admin = editAdmin.value

  if (Object.keys(change).length === 0) {
    cancelEdit()
    return
  }

  error.value = ''
  try {
    replaceUser(await updateUser(user.id, change))
    cancelEdit()
  } catch (e) {
    error.value = describeError(e)
  }
}

async function onDelete(user: User) {
  if (confirmingId.value !== user.id) {
    confirmingId.value = user.id
    return
  }
  error.value = ''
  try {
    replaceUser(await deleteUser(user.id))
    confirmingId.value = null
  } catch (e) {
    error.value = describeError(e)
  }
}

async function onRestore(user: User) {
  error.value = ''
  try {
    replaceUser(await restoreUser(user.id))
  } catch (e) {
    error.value = describeError(e)
  }
}

onMounted(async () => {
  try {
    users.value = await listUsers()
  } catch (e) {
    error.value = describeError(e)
  }
})
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Users</h1>
      <button v-if="!adding" type="button" class="button-primary user-new" @click="openAdd">
        New user
      </button>
    </header>

    <section v-if="adding" class="panel user-editor">
      <form class="field-form user-add" @submit.prevent="addAccount">
        <label class="field">
          <span>Email</span>
          <input v-model="newEmail" type="email" name="email" autocomplete="off" />
        </label>
        <label class="field">
          <span>Password</span>
          <input
            v-model="newPassword"
            type="password"
            name="password"
            minlength="8"
            autocomplete="new-password"
          />
        </label>
        <button type="submit" class="button-primary" :disabled="!canAdd">Add account</button>
        <button type="button" class="button-secondary user-add-cancel" @click="cancelAdd">
          Cancel
        </button>
      </form>
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent>
        <div class="search-row">
          <label class="field search-words">
            <span>Words</span>
            <input v-model="words" type="search" name="q" />
          </label>
        </div>
        <button type="submit" class="button-primary search-button">
          <span class="btn-icon" aria-hidden="true">🔍</span>
          <span class="btn-label">Search</span>
        </button>
        <div class="filter-row">
          <label class="field">
            <span>Account</span>
            <select v-model="status" name="status">
              <option value="">Any account</option>
              <option value="active">Active</option>
              <option value="deleted">Deleted</option>
            </select>
          </label>
          <label class="field">
            <span>Role</span>
            <select v-model="role" name="admin">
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
          v-for="user in filteredUsers"
          :key="user.id"
          class="row"
          :class="{ 'user-deleted': user.deleted }"
        >
          <form
            v-if="editingId === user.id"
            class="field-form user-edit"
            @submit.prevent="saveEdit(user)"
          >
            <label class="field">
              <span>Email</span>
              <input v-model="editEmail" type="email" name="email" required />
            </label>
            <label class="field">
              <span>New password (leave blank to keep)</span>
              <input
                v-model="editPassword"
                type="password"
                name="password"
                minlength="8"
                autocomplete="new-password"
              />
            </label>
            <label class="field search-mine">
              <input v-model="editAdmin" type="checkbox" name="is_admin" />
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
            </div>
            <span v-if="user.is_admin" class="badge">admin</span>
            <span v-if="user.deleted" class="badge user-deleted-badge">deleted</span>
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
                  @click="onDelete(user)"
                >
                  {{ confirmingId === user.id ? 'Confirm delete' : 'Delete' }}
                </button>
                <button
                  v-if="confirmingId === user.id"
                  type="button"
                  class="button-ghost user-keep"
                  @click="confirmingId = null"
                >
                  Keep
                </button>
              </template>
              <button
                v-else
                type="button"
                class="button-secondary user-restore"
                :aria-label="`Restore ${user.email}`"
                @click="onRestore(user)"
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