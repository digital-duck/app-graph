<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { deleteUser, listUsers, register, restoreUser, updateUser } from '../authApi'
import type { User, UserChange } from '../authApi'
import { ApiError } from '../http'

type StatusFilter = 'any' | 'active' | 'deleted'
type RoleFilter = 'any' | 'admin' | 'user'

const users = ref<User[]>([])
const error = ref('')

const adding = ref(false)
const newEmail = ref('')
const newPassword = ref('')

const words = ref('')
const status = ref<StatusFilter>('any')
const role = ref<RoleFilter>('any')

const editingId = ref<number | null>(null)
const editEmail = ref('')
const editPassword = ref('')
const editIsAdmin = ref(false)

const confirmingId = ref<number | null>(null)

const visibleUsers = computed(() => {
  const terms = words.value.toLowerCase().split(/\s+/).filter((term) => term !== '')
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
  const count = visibleUsers.value.length
  return count === 1 ? '1 account' : `${count} accounts`
})

function describeError(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 403) return 'Only an admin can manage accounts.'
    if (err.status === 404) return 'That account no longer exists.'
    if (err.status === 409) {
      return 'That email is already registered, or the change is not allowed: your own account and the last admin stay.'
    }
    if (err.status === 422) return 'Enter a valid email and a password of 8 to 72 characters.'
  }
  return 'Could not reach the server.'
}

function replaceUser(updated: User) {
  users.value = users.value.map((user) => (user.id === updated.id ? updated : user))
}

async function load() {
  error.value = ''
  try {
    users.value = await listUsers()
  } catch (err) {
    error.value = describeError(err)
  }
}

function openAdd() {
  adding.value = true
}

function closeAdd() {
  adding.value = false
  newEmail.value = ''
  newPassword.value = ''
}

async function submitAdd() {
  error.value = ''
  try {
    const created = await register(newEmail.value.trim(), newPassword.value)
    users.value = [...users.value, created]
    closeAdd()
  } catch (err) {
    error.value = describeError(err)
  }
}

function startEdit(user: User) {
  confirmingId.value = null
  editingId.value = user.id
  editEmail.value = user.email
  editPassword.value = ''
  editIsAdmin.value = user.is_admin
}

function cancelEdit() {
  editingId.value = null
}

async function saveEdit(user: User) {
  const change: UserChange = {}
  const email = editEmail.value.trim().toLowerCase()
  if (email !== user.email.trim().toLowerCase()) change.email = email
  if (editPassword.value !== '') change.password = editPassword.value
  if (editIsAdmin.value !== user.is_admin) change.is_admin = editIsAdmin.value

  if (Object.keys(change).length === 0) {
    cancelEdit()
    return
  }

  error.value = ''
  try {
    replaceUser(await updateUser(user.id, change))
    cancelEdit()
  } catch (err) {
    error.value = describeError(err)
  }
}

async function removeUser(user: User) {
  if (confirmingId.value !== user.id) {
    confirmingId.value = user.id
    return
  }
  error.value = ''
  try {
    replaceUser(await deleteUser(user.id))
    confirmingId.value = null
  } catch (err) {
    error.value = describeError(err)
  }
}

async function bringBack(user: User) {
  error.value = ''
  try {
    replaceUser(await restoreUser(user.id))
  } catch (err) {
    error.value = describeError(err)
  }
}

onMounted(load)
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Users</h1>
      <button v-if="!adding" type="button" class="button-primary user-new" @click="openAdd">New user</button>
    </header>

    <section v-if="adding" class="panel user-editor">
      <form class="field-form user-add" @submit.prevent="submitAdd">
        <label class="field">
          Email
          <input v-model="newEmail" type="email" name="email" required />
        </label>
        <label class="field">
          Password
          <input v-model="newPassword" type="password" name="password" minlength="8" required />
        </label>
        <div class="actions">
          <button type="submit" class="button-primary" :disabled="newEmail === '' || newPassword === ''">
            Add account
          </button>
          <button type="button" class="button-secondary user-add-cancel" @click="closeAdd">Cancel</button>
        </div>
      </form>
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent>
        <label class="field">
          Words
          <input v-model="words" type="search" name="q" />
        </label>
        <label class="field">
          Account
          <select v-model="status" name="status">
            <option value="any">Any account</option>
            <option value="active">Active</option>
            <option value="deleted">Deleted</option>
          </select>
        </label>
        <label class="field">
          Role
          <select v-model="role" name="admin">
            <option value="any">Any role</option>
            <option value="admin">Admin</option>
            <option value="user">User</option>
          </select>
        </label>
        <button type="submit" class="button-secondary">Search</button>
      </form>
    </section>

    <section class="panel user-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p class="muted user-count">{{ countLabel }}</p>
      <ul class="rows">
        <li v-for="user in visibleUsers" :key="user.id" class="row" :class="{ 'user-deleted': user.deleted }">
          <form
            v-if="editingId === user.id"
            class="field-form user-edit"
            @submit.prevent="saveEdit(user)"
          >
            <label class="field">
              Email
              <input v-model="editEmail" type="email" name="email" required />
            </label>
            <label class="field">
              New password (leave blank to keep)
              <input v-model="editPassword" type="password" name="password" minlength="8" />
            </label>
            <label class="field search-mine">
              <span>
                <input v-model="editIsAdmin" type="checkbox" name="is_admin" />
                Admin
              </span>
            </label>
            <div class="actions">
              <button type="submit" class="button-primary user-save">Save</button>
              <button type="button" class="button-secondary user-cancel" @click="cancelEdit">Cancel</button>
            </div>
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
                @click="bringBack(user)"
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