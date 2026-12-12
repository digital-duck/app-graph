import { useEffect, useState } from 'react';
import { Alert, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLocalSearchParams, useRouter } from 'expo-router';
import {
  deleteContact,
  getContact,
  updateContact,
  type Contact,
  type ContactChanges,
  type Detail,
} from '../../contactsApi';
import { ContactFields, type ContactValue } from '../../components/ContactFields';
import { ApiError } from '../../http';

const NOT_FOUND = 'Contact not found.';

function loadMessage(error: unknown): string {
  if (error instanceof ApiError && error.status === 404) return NOT_FOUND;
  return error instanceof Error ? error.message : String(error);
}

function saveMessage(error: unknown): string {
  if (error instanceof ApiError && error.status !== undefined) return error.detail;
  return error instanceof Error ? error.message : String(error);
}

function toDraft(contact: Contact): ContactValue {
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

function parseTags(text: string): string[] {
  return text
    .split(',')
    .map((tag) => tag.trim())
    .filter((tag) => tag.length > 0);
}

function sameTags(a: string[], b: string[]): boolean {
  return a.length === b.length && a.every((tag, i) => tag === b[i]);
}

function sameDetails(a: Detail[], b: Detail[]): boolean {
  return (
    a.length === b.length &&
    a.every(
      (detail, i) =>
        detail.kind === b[i].kind && detail.label === b[i].label && detail.value === b[i].value,
    )
  );
}

function openLink(url: string): void {
  Promise.resolve(Linking.openURL(url)).catch(() => {});
}

export default function ContactDetail() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id?: string | string[] }>();
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id;
  const id = Number(rawId);

  const [contact, setContact] = useState<Contact | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<ContactValue | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(null);
    getContact(id)
      .then((loaded) => {
        if (active) setContact(loaded);
      })
      .catch((error: unknown) => {
        if (active) setLoadError(loadMessage(error));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const reloadAfterRejection = () => {
    getContact(id)
      .then((loaded) => {
        setContact(loaded);
        setEditing(false);
      })
      .catch((error: unknown) => {
        if (error instanceof ApiError && error.status === 404) {
          setContact(null);
          setLoadError(NOT_FOUND);
        }
      });
  };

  const startEditing = () => {
    if (!contact) return;
    setDraft(toDraft(contact));
    setActionError(null);
    setEditing(true);
  };

  const cancelEditing = () => {
    setEditing(false);
    setDraft(null);
    setActionError(null);
  };

  const save = async () => {
    if (!contact || !draft) return;
    const name = draft.name.trim();
    if (name === '') {
      setActionError('A name is needed.');
      return;
    }

    const changes: ContactChanges = {};
    if (name !== contact.name) changes.name = name;
    if (draft.kind !== contact.kind) changes.kind = draft.kind;
    const organisation = draft.organisation.trim();
    if (organisation !== contact.organisation) changes.organisation = organisation;
    const jobTitle = draft.job_title.trim();
    if (jobTitle !== contact.job_title) changes.job_title = jobTitle;
    const notes = draft.notes.trim();
    if (notes !== contact.notes) changes.notes = notes;
    const tags = parseTags(draft.tags);
    if (!sameTags(tags, contact.tags)) changes.tags = tags;
    const details: Detail[] = draft.details
      .filter((detail) => detail.value.trim() !== '')
      .map((detail) => ({
        kind: detail.kind,
        label: detail.label.trim(),
        value: detail.value.trim(),
      }));
    if (!sameDetails(details, contact.details)) changes.details = details;

    if (Object.keys(changes).length === 0) {
      cancelEditing();
      return;
    }

    setActionError(null);
    try {
      const saved = await updateContact(id, changes);
      setContact(saved);
      setEditing(false);
      setDraft(null);
    } catch (error) {
      setActionError(saveMessage(error));
      if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
        reloadAfterRejection();
      }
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
            } else {
              setActionError(saveMessage(error));
            }
          }
        },
      },
    ]);
  };

  const backButton = (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Back"
      onPress={() => router.back()}
      style={styles.button}
    >
      <Text style={styles.buttonText}>Back</Text>
    </Pressable>
  );

  const openDetail = (detail: Detail) => {
    if (detail.kind === 'email') openLink(`mailto:${detail.value}`);
    else if (detail.kind === 'phone') openLink(`tel:${detail.value.replace(/\s+/g, '')}`);
    else openLink(detail.value);
  };

  const renderBody = () => {
    if (loading) return null;
    if (loadError !== null) return <Text style={styles.error}>{loadError}</Text>;
    if (!contact) return null;

    if (editing && draft) {
      return (
        <>
          <Text accessibilityRole="header" style={styles.title}>
            Edit contact
          </Text>
          <ContactFields value={draft} onChange={setDraft} />
          {actionError !== null && <Text style={styles.error}>{actionError}</Text>}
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
        </>
      );
    }

    return (
      <>
        <Text accessibilityRole="header" style={styles.title}>
          {contact.name}
        </Text>
        <Text>{`Kind: ${contact.kind}`}</Text>
        <Text>{contact.project_name ?? 'Personal'}</Text>
        {contact.organisation.trim() !== '' && <Text>{contact.organisation}</Text>}
        {contact.job_title.trim() !== '' && <Text>{contact.job_title}</Text>}
        {contact.tags.length > 0 && <Text>{`Tags: ${contact.tags.join(', ')}`}</Text>}
        {contact.notes.trim() !== '' && <Text>{contact.notes}</Text>}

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

        {contact.tasks.length > 0 && (
          <>
            <Text style={styles.section}>Linked tasks</Text>
            {contact.tasks.map((task) => (
              <Pressable
                key={task.id}
                accessibilityRole="button"
                accessibilityLabel={`Open task ${task.title}`}
                onPress={() => router.push(`/project/${task.project_id}/task/${task.id}`)}
              >
                <Text style={styles.link}>{task.title}</Text>
              </Pressable>
            ))}
          </>
        )}

        {contact.linked_notes.length > 0 && (
          <>
            <Text style={styles.section}>Linked notes</Text>
            {contact.linked_notes.map((note) => (
              <Pressable
                key={note.id}
                accessibilityRole="button"
                accessibilityLabel={`Open note ${note.title}`}
                onPress={() => router.push(`/note/${note.id}`)}
              >
                <Text style={styles.link}>{note.title}</Text>
              </Pressable>
            ))}
          </>
        )}

        {actionError !== null && <Text style={styles.error}>{actionError}</Text>}

        {contact.can_edit && (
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
              style={styles.dangerButton}
            >
              <Text style={styles.dangerText}>Delete contact</Text>
            </Pressable>
          </View>
        )}
      </>
    );
  };

  return (
    <SafeAreaView style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content}>
        {backButton}
        {renderBody()}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#fff' },
  content: { padding: 16, gap: 10 },
  title: { fontSize: 24, fontWeight: '700' },
  section: { fontSize: 18, fontWeight: '600', marginTop: 8 },
  row: { flexDirection: 'row', gap: 8, flexWrap: 'wrap' },
  link: { color: '#2563eb' },
  error: { color: '#b91c1c' },
  button: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#2563eb',
  },
  buttonText: { color: '#2563eb' },
  dangerButton: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#b91c1c',
  },
  dangerText: { color: '#b91c1c' },
});