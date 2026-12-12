import { useCallback, useState } from 'react';
import { Alert, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import {
  deleteContact,
  getContact,
  updateContact,
  type Contact,
  type ContactChanges,
  type Detail,
} from '../../contactsApi';
import { ApiError } from '../../http';
import { ActionButton } from '../../components/ActionButton';
import { ContactFields, type ContactValue } from '../../components/ContactFields';

const NOT_FOUND = 'Contact not found.';

function toValue(contact: Contact): ContactValue {
  return {
    kind: contact.kind,
    name: contact.name,
    organisation: contact.organisation,
    job_title: contact.job_title,
    notes: contact.notes,
    tags: contact.tags.join(', '),
    details: contact.details.map((detail) => ({ ...detail })),
  };
}

function splitTags(text: string): string[] {
  return text
    .split(',')
    .map((tag) => tag.trim())
    .filter((tag) => tag.length > 0);
}

function sameList<T>(a: T[], b: T[], same: (x: T, y: T) => boolean): boolean {
  return a.length === b.length && a.every((item, i) => same(item, b[i]));
}

function sameDetail(a: Detail, b: Detail): boolean {
  return a.kind === b.kind && a.label === b.label && a.value === b.value;
}

function detailUrl(detail: Detail): string {
  if (detail.kind === 'email') return `mailto:${detail.value}`;
  if (detail.kind === 'phone') return `tel:${detail.value.replace(/\s+/g, '')}`;
  return detail.value;
}

function errorText(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message;
  }
  return error instanceof Error ? error.message : String(error);
}

export default function ContactDetail() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id;
  const id = Number(rawId);

  const [contact, setContact] = useState<Contact | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<ContactValue | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  const load = useCallback(async (): Promise<void> => {
    try {
      const loaded = await getContact(id);
      setContact(loaded);
      setLoadError(null);
    } catch (error) {
      setContact(null);
      if (error instanceof ApiError && error.status === 404) {
        setLoadError(NOT_FOUND);
      } else {
        setLoadError(errorText(error) === '' ? 'Error' : (error instanceof Error ? error.message : String(error)));
      }
    } finally {
      setLoading(false);
    }
  }, [id]);

  useFocusLoad(load);

  const startEditing = () => {
    if (!contact) return;
    setDraft(toValue(contact));
    setSaveError(null);
    setEditing(true);
  };

  const cancelEditing = () => {
    setEditing(false);
    setDraft(null);
    setSaveError(null);
  };

  const save = async () => {
    if (!contact || !draft) return;
    const name = draft.name.trim();
    if (name === '') {
      setSaveError('A name is needed.');
      return;
    }
    const changes: ContactChanges = {};
    if (name !== contact.name) changes.name = name;
    const organisation = draft.organisation.trim();
    if (organisation !== contact.organisation) changes.organisation = organisation;
    const jobTitle = draft.job_title.trim();
    if (jobTitle !== contact.job_title) changes.job_title = jobTitle;
    const notes = draft.notes.trim();
    if (notes !== contact.notes) changes.notes = notes;
    const tags = splitTags(draft.tags);
    if (!sameList(tags, contact.tags, (x, y) => x === y)) changes.tags = tags;
    const details = draft.details
      .filter((detail) => detail.value.trim() !== '')
      .map((detail) => ({
        kind: detail.kind,
        label: detail.label.trim(),
        value: detail.value.trim(),
      }));
    if (!sameList(details, contact.details, sameDetail)) changes.details = details;

    if (Object.keys(changes).length === 0) {
      cancelEditing();
      return;
    }

    try {
      const saved = await updateContact(id, changes);
      setContact(saved);
      setEditing(false);
      setDraft(null);
      setSaveError(null);
    } catch (error) {
      if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
        setSaveError(error.detail);
        setEditing(false);
        setDraft(null);
        await load();
        return;
      }
      setSaveError(errorText(error));
    }
  };

  const confirmDelete = () => {
    if (!contact) return;
    Alert.alert('Delete contact', `Delete "${contact.name}"?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          try {
            await deleteContact(id);
            router.back();
          } catch (error) {
            if (error instanceof ApiError && error.status === 404) {
              router.back();
              return;
            }
            setSaveError(errorText(error));
          }
        },
      },
    ]);
  };

  const openDetail = (detail: Detail) => {
    Linking.openURL(detailUrl(detail)).catch(() => undefined);
  };

  const back = <ActionButton label="Back" onPress={() => router.back()} />;

  if (loading) {
    return (
      <View style={styles.container}>
        <View style={styles.content}>{back}</View>
      </View>
    );
  }

  if (!contact) {
    return (
      <View style={styles.container}>
        <ScrollView contentContainerStyle={styles.content}>
          {back}
          {loadError ? <Text>{loadError}</Text> : null}
        </ScrollView>
      </View>
    );
  }

  if (editing && draft) {
    return (
      <View style={styles.container}>
        <ScrollView contentContainerStyle={styles.content}>
          {back}
          <Text accessibilityRole="header" style={styles.title}>
            Edit contact
          </Text>
          <ContactFields value={draft} onChange={setDraft} />
          {saveError ? <Text style={styles.error}>{saveError}</Text> : null}
          <View style={styles.row}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Save"
              onPress={save}
              style={styles.button}
            >
              <Text style={styles.buttonText}>Save</Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Cancel"
              onPress={cancelEditing}
              style={styles.button}
            >
              <Text style={styles.buttonText}>Cancel</Text>
            </Pressable>
          </View>
        </ScrollView>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.content}>
        {back}
        <Text accessibilityRole="header" style={styles.title}>
          {contact.name}
        </Text>
        <Text>{`Kind: ${contact.kind}`}</Text>
        <Text>{contact.project_name ?? 'Personal'}</Text>
        {contact.organisation.trim() !== '' ? <Text>{contact.organisation}</Text> : null}
        {contact.job_title.trim() !== '' ? <Text>{contact.job_title}</Text> : null}
        {contact.tags.length > 0 ? <Text>{`Tags: ${contact.tags.join(', ')}`}</Text> : null}
        {contact.notes.trim() !== '' ? <Text>{contact.notes}</Text> : null}

        {contact.details.map((detail, index) => {
          const text = detail.label.trim() !== '' ? `${detail.label}: ${detail.value}` : detail.value;
          if (detail.kind === 'address') {
            return <Text key={index}>{text}</Text>;
          }
          return (
            <Pressable
              key={index}
              accessibilityRole="link"
              accessibilityLabel={`Open ${detail.kind} ${detail.value}`}
              onPress={() => openDetail(detail)}
            >
              <Text style={styles.link}>{text}</Text>
            </Pressable>
          );
        })}

        {contact.tasks.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Linked tasks</Text>
            {contact.tasks.map((task) => (
              <Pressable
                key={task.id}
                accessibilityRole="button"
                accessibilityLabel={`Open task ${task.title}`}
                onPress={() => router.push(`project/${task.project_id}/task/${task.id}` as never)}
              >
                <Text style={styles.link}>{task.title}</Text>
              </Pressable>
            ))}
          </View>
        ) : null}

        {contact.linked_notes.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Linked notes</Text>
            {contact.linked_notes.map((note) => (
              <Pressable
                key={note.id}
                accessibilityRole="button"
                accessibilityLabel={`Open note ${note.title}`}
                onPress={() => router.push(`note/${note.id}` as never)}
              >
                <Text style={styles.link}>{note.title}</Text>
              </Pressable>
            ))}
          </View>
        ) : null}

        {saveError ? <Text style={styles.error}>{saveError}</Text> : null}

        {contact.can_edit ? (
          <View style={styles.row}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Edit"
              onPress={startEditing}
              style={styles.button}
            >
              <Text style={styles.buttonText}>Edit</Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Delete contact"
              onPress={confirmDelete}
              style={styles.button}
            >
              <Text style={styles.buttonText}>Delete contact</Text>
            </Pressable>
          </View>
        ) : null}
      </ScrollView>
    </View>
  );
}

function useFocusLoad(load: () => Promise<void>): void {
  const { useFocusEffect } = require('expo-router') as typeof import('expo-router');
  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  content: { padding: 16, gap: 12 },
  title: { fontSize: 24, fontWeight: 'bold' },
  section: { gap: 8 },
  sectionTitle: { fontSize: 18, fontWeight: 'bold' },
  link: { color: '#2563eb' },
  error: { color: '#b00020' },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  button: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#2563eb',
  },
  buttonText: { color: '#2563eb' },
});