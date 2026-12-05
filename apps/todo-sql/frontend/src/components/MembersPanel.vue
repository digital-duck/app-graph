<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { fetchCurrentUser } from '../authApi'
import { ApiError } from '../http'
import { addMember, listMembers, removeMember, ROLES, setMemberRole } from '../projectsApi'
import type { Member, Role } from '../projectsApi'

const props = defineProps<{
  projectId: number
  role: Role
}>()

const emit = defineEmits<{
  // the signed-in user's own membership changed
  changed: []
  left: []
  // the member list changed: who can be assigned, and perhaps who still is
  updated: []
}>()

const members = ref<Member[]>([])
const myId = ref<number | null>(null)
const email = ref<string>('')
const newRole = ref<Role>('member')
const error = ref<string>('')

const canManage = computed(() => props.role === 'owner' || props.role === 'manager')
// only an owner hands out ownership or touches another owner
const grantable = computed(() => ROLES.filter((r) => r !== 'owner' || props.role === 'owner'))
const mayEdit = (member: Member) => canManage.value && (member.role !== 'owner' || props.role === 'owner')

const MESSAGES: Record<number, string> = {
  403: 'Your role does not allow that.',
  404: 'There is no account with that email.',
  409: 'That is not possible: the person is already a member, or the project would have no owner.',
}

async function attempt(action: () => Promise<void>) {
  try {
    await action()
    error.value = ''
  } catch (failure) {
    error.value = MESSAGES[failure instanceof ApiError ? failure.status : 0] ?? 'Could not reach the server.'
  }
}

async function load() {
  members.value = await listMembers(props.projectId)
}

onMounted(() =>
  attempt(async () => {
    myId.value = (await fetchCurrentUser()).id
    await load()
  }),
)

async function onAdd() {
  if (!email.value.trim()) return
  await attempt(async () => {
    await addMember(props.projectId, email.value.trim(), newRole.value)
    email.value = ''
    await load()
    emit('updated')
  })
}

async function onRole(member: Member, event: Event) {
  const select = event.target as HTMLSelectElement
  await attempt(async () => {
    await setMemberRole(props.projectId, member.user_id, select.value as Role)
    await load()
    emit('updated')
    if (member.user_id === myId.value) emit('changed')
  })
  if (error.value) select.value = member.role
}

async function onRemove(member: Member) {
  await attempt(async () => {
    await removeMember(props.projectId, member.user_id)
    if (member.user_id === myId.value) {
      emit('left')
      return
    }
    await load()
    emit('updated')
  })
}
</script>

<template>
  <section class="panel members-panel">
    <h2>Members</h2>
    <p v-if="error" class="page-error" role="alert">{{ error }}</p>
    <ul class="rows">
      <li v-for="member in members" :key="member.user_id" class="row">
        <span class="row-main">{{ member.email }}</span>
        <select v-if="mayEdit(member)" :value="member.role" :aria-label="`Role of ${member.email}`" @change="onRole(member, $event)">
          <option v-for="r in grantable" :key="r" :value="r">{{ r }}</option>
        </select>
        <span v-else class="badge">{{ member.role }}</span>
        <button v-if="member.user_id === myId" type="button" class="button-ghost" @click="onRemove(member)">Leave</button>
        <button
          v-else-if="mayEdit(member)"
          type="button"
          class="button-ghost"
          :aria-label="`Remove ${member.email}`"
          @click="onRemove(member)"
        >
          Remove
        </button>
      </li>
    </ul>
    <form v-if="canManage" class="inline-form" @submit.prevent="onAdd">
      <input v-model="email" type="email" aria-label="Email of the new member" placeholder="Email of an existing account" />
      <select v-model="newRole" aria-label="Role of the new member">
        <option v-for="r in grantable" :key="r" :value="r">{{ r }}</option>
      </select>
      <button type="submit" class="button-primary" :disabled="!email.trim()">Add member</button>
    </form>
  </section>
</template>
