<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { deleteUser, listUsers, register, restoreUser, updateUser } from '../authApi'
import type { UserChange } from '../authApi'
import type { User } from '../authApi'
import { ApiError } from '../http'

const users = ref<User[]>([])
const email = ref<string>('')
const password = ref<string>('')
const error = ref<string>('')
const adding = ref<boolean>(false)
const filters = reactive({ q: '', status: '', admin: '' })

const shown = computed(() => {
  const words = filters.q.toLowerCase().split(/\s+/).filter(Boolean)
  return users.value.filter(
    (u) =>
      (!filters.status || (filters.status === 'deleted') === u.deleted) &&
      (!filters.admin || (filters.admin === 'admin') === u.is_admin) &&
      words.every((w) => u.email.includes(w)),
  )
})
const count = computed(() => (shown.value.length === 1 ? '1 account' : `${shown.value.length} accounts`))

const MESSAGES: Record<number, string> = {
  403: 'Only an admin can manage accounts.',
  404: 'That account no longer exists.',
  409: 'That email is already registered, or the change is not allowed: your own account and the last admin stay.',
  422: 'Enter a valid email and a password of 8 to 72 characters.',
}

// the account being edited, and the one waiting for a second click on Delete
const editing = ref<User | null>(null)
const draft = reactive({ email: '', password: '', is_admin: false })
const confirming = ref<number | null>(null)

function startEdit(user: User) {
  confirming.value = null
  editing.value = user
  Object.assign(draft, { email: user.email, password: '', is_admin: user.is_admin })
}

async function onSave() {
  const user = editing.value
  if (!user) return
  const change: UserChange = {}
  if (draft.email.trim().toLowerCase() !== user.email) change.email = draft.email
  if (draft.password) change.password = draft.password
  if (draft.is_admin !== user.is_admin) change.is_admin = draft.is_admin
  if (Object.keys(change).length === 0) {
    editing.value = null
    return
  }
  await attempt(async () => {
    const saved = await updateUser(user.id, change)
    users.value = users.value.map((u) => (u.id === saved.id ? saved : u))
    editing.value = null
  })
}

async function onDelete(user: User) {
  if (confirming.value !== user.id) {
    editing.value = null
    confirming.value = user.id
    return
  }
  await attempt(async () => {
    const gone = await deleteUser(user.id)
    users.value = users.value.map((u) => (u.id === gone.id ? gone : u))
    confirming.value = null
  })
}

async function onRestore(user: User) {
  await attempt(async () => {
    const back = await restoreUser(user.id)
    users.value = users.value.map((u) => (u.id === back.id ? back : u))
  })
}

async function attempt(action: () => Promise<void>) {
  try {
    await action()
    error.value = ''
  } catch (failure) {
    error.value = MESSAGES[failure instanceof ApiError ? failure.status : 0] ?? 'Could not reach the server.'
  }
}

onMounted(() =>
  attempt(async () => {
    users.value = await listUsers()
  }),
)

async function onAdd() {
  await attempt(async () => {
    const created = await register(email.value, password.value)
    users.value = [...users.value, created]
    email.value = ''
    password.value = ''
    adding.value = false
  })
}
</script>

<template>
  <main class="page">
    <header class="page-header">
      <h1>Users</h1>
      <button v-if="!adding" type="button" class="button-primary user-new" @click="adding = true">New user</button>
    </header>

    <section v-if="adding" class="panel user-editor">
      <form class="field-form user-add" @submit.prevent="onAdd">
        <label class="field">
          Email
          <input v-model="email" type="email" autocomplete="off" required />
        </label>
        <label class="field">
          Initial password
          <input v-model="password" type="password" autocomplete="new-password" minlength="8" required />
        </label>
        <div class="actions field-wide">
          <button type="submit" class="button-primary" :disabled="!email || !password">Add account</button>
          <button type="button" class="button-secondary user-add-cancel" @click="adding = false">Cancel</button>
        </div>
      </form>
    </section>

    <section class="panel">
      <form class="field-form search-form" role="search" @submit.prevent>
        <label class="field field-wide">
          Words
          <input v-model="filters.q" name="q" type="text" maxlength="200" autocomplete="off" placeholder="Email" />
        </label>
        <label class="field">
          Account
          <select v-model="filters.status" name="status">
            <option value="">Any account</option>
            <option value="active">Active</option>
            <option value="deleted">Deleted</option>
          </select>
        </label>
        <label class="field">
          Role
          <select v-model="filters.admin" name="admin">
            <option value="">Any role</option>
            <option value="admin">Admin</option>
            <option value="user">User</option>
          </select>
        </label>
        <div class="actions">
          <button type="submit" class="button-primary">Search</button>
        </div>
      </form>
    </section>

    <section class="panel user-results">
      <p v-if="error" class="page-error" role="alert">{{ error }}</p>
      <p class="muted user-count">{{ count }}</p>
      <ul class="rows">
        <li v-for="user in shown" :key="user.id" class="row" :class="{ 'user-deleted': user.deleted }">
          <form v-if="editing?.id === user.id" class="field-form user-edit" @submit.prevent="onSave">
            <label class="field">
              Email
              <input v-model="draft.email" name="email" type="email" autocomplete="off" required />
            </label>
            <label class="field">
              New password (leave blank to keep)
              <input v-model="draft.password" name="password" type="password" autocomplete="new-password" minlength="8" />
            </label>
            <label class="field search-mine">
              <span><input v-model="draft.is_admin" name="is_admin" type="checkbox" /> Admin</span>
            </label>
            <div class="actions field-wide">
              <button type="submit" class="button-primary user-save">Save</button>
              <button type="button" class="button-secondary user-cancel" @click="editing = null">Cancel</button>
            </div>
          </form>
          <template v-else>
            <span class="row-main">{{ user.email }}</span>
            <span v-if="user.is_admin" class="badge badge-active">admin</span>
            <span v-if="user.deleted" class="badge user-deleted-badge">deleted</span>
            <div v-if="user.deleted" class="actions">
              <button type="button" class="button-secondary user-restore" :aria-label="`Restore ${user.email}`" @click="onRestore(user)">Restore</button>
            </div>
            <div v-else class="actions">
              <button type="button" class="button-secondary user-edit-button" :aria-label="`Edit ${user.email}`" @click="startEdit(user)">Edit</button>
              <button type="button" class="button-ghost user-delete" :aria-label="`Delete ${user.email}`" @click="onDelete(user)">
                {{ confirming === user.id ? 'Confirm delete' : 'Delete' }}
              </button>
              <button v-if="confirming === user.id" type="button" class="button-ghost user-keep" @click="confirming = null">Keep</button>
            </div>
          </template>
        </li>
      </ul>
    </section>
  </main>
</template>
