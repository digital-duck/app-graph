import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { ApiError } from '../http';
import { ROLES, ROLE_NAMES } from '../projectsApi';
import type { Role } from '../projectsApi';
import { addMember, listMembers, removeMember, setMemberRole } from '../teamApi';
import type { Member } from '../teamApi';

type Props = { projectId: number; role: Role };

function describeError(error: unknown): string {
  if (error instanceof ApiError && error.status !== undefined) {
    return error.detail;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return String(error);
}

export function MemberList({ projectId, role }: Props) {
  const [members, setMembers] = useState<Member[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [email, setEmail] = useState('');
  const [newRole, setNewRole] = useState<Role>('member');

  const canManage = role === 'owner' || role === 'manager';
  const choices = ROLES.filter((r) => r !== 'owner' || role === 'owner');

  useEffect(() => {
    let active = true;
    listMembers(projectId)
      .then((list) => {
        if (active) {
          setMembers(list);
          setLoadError(null);
        }
      })
      .catch((error: unknown) => {
        if (active) setLoadError(describeError(error));
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  const changeRole = async (member: Member, next: Role) => {
    setActionError(null);
    try {
      const updated = await setMemberRole(projectId, member.user_id, next);
      setMembers((current) =>
        current.map((m) => (m.user_id === member.user_id ? updated : m)),
      );
    } catch (error) {
      setActionError(describeError(error));
    }
  };

  const remove = async (member: Member) => {
    setActionError(null);
    try {
      await removeMember(projectId, member.user_id);
      setMembers((current) => current.filter((m) => m.user_id !== member.user_id));
    } catch (error) {
      setActionError(describeError(error));
    }
  };

  const add = async () => {
    const trimmed = email.trim();
    if (trimmed.length === 0) {
      setActionError('An email is needed.');
      return;
    }
    setActionError(null);
    try {
      const created = await addMember(projectId, trimmed, newRole);
      setMembers((current) => [...current, created]);
      setEmail('');
    } catch (error) {
      setActionError(describeError(error));
    }
  };

  return (
    <View style={styles.container}>
      <Text accessibilityRole="header" style={styles.header}>
        Team
      </Text>
      {loadError !== null && <Text style={styles.error}>{loadError}</Text>}
      {members.map((member) => (
        <View key={member.user_id} style={styles.row}>
          <View style={styles.rowInfo}>
            <Text style={styles.email}>{member.email}</Text>
            <Text>{ROLE_NAMES[member.role]}</Text>
          </View>
          {canManage && (
            <View style={styles.controls}>
              {choices.map((r) => (
                <Pressable
                  key={r}
                  accessibilityRole="radio"
                  accessibilityLabel={`${ROLE_NAMES[r]} ${member.email}`}
                  accessibilityState={{ selected: member.role === r }}
                  onPress={() => changeRole(member, r)}
                  style={[styles.chip, member.role === r && styles.chipSelected]}
                >
                  <Text>{ROLE_NAMES[r]}</Text>
                </Pressable>
              ))}
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={`Remove ${member.email}`}
                onPress={() => remove(member)}
                style={styles.chip}
              >
                <Text>Remove</Text>
              </Pressable>
            </View>
          )}
        </View>
      ))}
      {canManage && (
        <View style={styles.form}>
          <TextInput
            style={styles.input}
            placeholder="Member email"
            accessibilityLabel="Member email"
            value={email}
            onChangeText={setEmail}
            autoCapitalize="none"
            keyboardType="email-address"
          />
          <View style={styles.controls}>
            {choices.map((r) => (
              <Pressable
                key={r}
                accessibilityRole="radio"
                accessibilityLabel={ROLE_NAMES[r]}
                accessibilityState={{ selected: newRole === r }}
                onPress={() => setNewRole(r)}
                style={[styles.chip, newRole === r && styles.chipSelected]}
              >
                <Text>{ROLE_NAMES[r]}</Text>
              </Pressable>
            ))}
          </View>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Add member"
            onPress={add}
            style={styles.addButton}
          >
            <Text>Add member</Text>
          </Pressable>
        </View>
      )}
      {actionError !== null && <Text style={styles.error}>{actionError}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { padding: 16 },
  header: { fontSize: 20, fontWeight: '600', marginBottom: 8 },
  row: { paddingVertical: 8, borderBottomWidth: StyleSheet.hairlineWidth, borderColor: '#ccc' },
  rowInfo: { flexDirection: 'row', justifyContent: 'space-between' },
  email: { fontWeight: '500' },
  controls: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 6 },
  chip: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: '#999',
  },
  chipSelected: { backgroundColor: '#d6e4ff', borderColor: '#3366cc' },
  form: { marginTop: 16 },
  input: { borderWidth: 1, borderColor: '#999', borderRadius: 6, padding: 8 },
  addButton: {
    marginTop: 8,
    alignSelf: 'flex-start',
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 6,
    borderWidth: 1,
    borderColor: '#3366cc',
  },
  error: { color: '#b00020', marginTop: 8 },
});