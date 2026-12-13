<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { fetchCurrentUser } from '../authApi';
import { ApiError } from '../http';
import { addMember, listMembers, removeMember, ROLES, setMemberRole } from '../projectsApi';
import type { Member, Role } from '../projectsApi';

const props = defineProps<{ projectId: number; role: Role }>();

const emit = defineEmits<{
  changed: [];
  left: [];
  updated: [];
}>();

const members = ref<Member[]>([]);
const currentUserId = ref<number | null>(null);
const error = ref<string | null>(null);
const newEmail = ref('');
const newRole = ref<Role>('member');

const canManage = computed(() => props.role === 'owner' || props.role === 'manager');
const offeredRoles = computed(() => ROLES.filter((role) => role !== 'owner' || props.role === 'owner'));

function describeError(e: unknown, notFoundMessage: string): string {
  if (e instanceof ApiError) {
    if (e.status === 404) return notFoundMessage;
    if (e.status === 403) return 'You are not allowed to do that.';
    if (e.status === 409) return 'That change conflicts with the current members.';
  }
  return 'Something went wrong. Please try again.';
}

function isEditable(member: Member): boolean {
  return props.role === 'owner' || (props.role === 'manager' && member.role !== 'owner');
}

function isSelf(member: Member): boolean {
  return member.user_id === currentUserId.value;
}

function toRole(value: string): Role | undefined {
  return ROLES.find((role) => role === value);
}

async function refresh(): Promise<void> {
  members.value = await listMembers(props.projectId);
}

async function onRoleChange(member: Member, event: Event): Promise<void> {
  const select = event.target as HTMLSelectElement;
  const role = toRole(select.value);
  if (!role || role === member.role) return;
  error.value = null;
  try {
    await setMemberRole(props.projectId, member.user_id, role);
    await refresh();
    if (isSelf(member)) emit('changed');
    emit('updated');
  } catch (e) {
    select.value = member.role;
    error.value = describeError(e, 'That member no longer exists.');
  }
}

async function onRemove(member: Member): Promise<void> {
  error.value = null;
  const leaving = isSelf(member);
  try {
    await removeMember(props.projectId, member.user_id);
    if (leaving) {
      emit('left');
      return;
    }
    await refresh();
    emit('updated');
  } catch (e) {
    error.value = describeError(e, 'That member no longer exists.');
  }
}

async function onAdd(): Promise<void> {
  error.value = null;
  try {
    await addMember(props.projectId, newEmail.value.trim(), newRole.value);
    newEmail.value = '';
    await refresh();
    emit('updated');
  } catch (e) {
    error.value = describeError(e, 'There is no account with that email.');
  }
}

onMounted(async () => {
  try {
    const [user, list] = await Promise.all([fetchCurrentUser(), listMembers(props.projectId)]);
    currentUserId.value = user.id;
    members.value = list;
  } catch (e) {
    error.value = describeError(e, 'Members could not be loaded.');
  }
});
</script>

<template>
  <section class="panel members-panel">
    <div class="panel-header">
      <h2>Members</h2>
    </div>

    <p v-if="error" class="page-error" role="alert">{{ error }}</p>

    <ul class="rows">
      <li v-for="member in members" :key="member.user_id" class="row">
        <span class="row-main">{{ member.email }}</span>
        <div class="actions">
          <select
            v-if="isEditable(member)"
            :value="member.role"
            :aria-label="`Role for ${member.email}`"
            @change="onRoleChange(member, $event)"
          >
            <option
              v-for="option in ROLES.filter((r) => r !== 'owner' || props.role === 'owner')"
              :key="option"
              :value="option"
            >
              {{ option }}
            </option>
          </select>
          <span v-else class="badge">{{ member.role }}</span>
          <button v-if="isSelf(member)" type="button" @click="onRemove(member)">Leave</button>
          <button v-else-if="isEditable(member)" type="button" @click="onRemove(member)">Remove</button>
        </div>
      </li>
    </ul>

    <form v-if="canManage" class="inline-form" @submit.prevent="onAdd">
      <input v-model="newEmail" type="email" required placeholder="Email" aria-label="Email" />
      <select v-model="newRole" aria-label="Role">
        <option v-for="option in offeredRoles" :key="option" :value="option">{{ option }}</option>
      </select>
      <button type="submit">Add member</button>
    </form>
  </section>
</template>