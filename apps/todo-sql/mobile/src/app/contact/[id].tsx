import { useCallback, useEffect, useState } from 'react';
import { Alert, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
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

const NOT_FOUND_TEXT = 'Contact not found.';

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

function cleanDetails(details: Detail[]): Detail[] {
  return details
    .filter((detail) => detail.value.trim().length > 0)
    .map((detail) => ({
      kind: detail.kind,
      label: detail.label.trim(),
      value: detail.value.trim(),
    }));
}

function sameJson(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}

function buildChanges(contact: Contact, value: ContactValue): ContactChanges {
  const changes: ContactChanges = {};
  const name = value.name.trim();
  const organisation = value.organisation.trim();
  const jobTitle = value.job_title.trim();
  const notes = value.notes.trim();
  const tags = splitTags(value.tags);
  const details = cleanDetails(value.details);
  const currentDetails = contact.details.map((detail) => ({
    kind: detail.kind,
    label: detail.label,
    value: detail.value,
  }));

  if (value.kind !== contact.kind) changes.kind = value.kind;
  if (name !== contact.name) changes.name = name;
  if (organisation !== contact.organisation) changes.organisation = organisation;
  if (jobTitle !== contact.job_title) changes.job_title = jobTitle;
  if (notes !== contact.notes) changes.notes = notes;
  if (!sameJson(tags, contact.tags)) changes.tags = tags;
  if (!sameJson(details, currentDetails)) changes.details = details;
  return changes;
}

function openLink(url: string): void {
  Linking.openURL(url).catch(() => {});
}

function linkFor(detail: Detail): string {
  if (detail.kind === 'email') return `mailto:${detail.value}`;
  if (detail.kind === 'phone') return `tel:${detail.value.replace(/\s+/g, '')}`;
  return detail.value;
}

export default function ContactDetail() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id;
  const id = Number(rawId);

  const [contact, setContact] = useState<Contact | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState<ContactValue | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    getContact(id)
      .then((loaded) => {
        if (active) setContact(loaded);
      })
      .catch((error: unknown) => {
        if (!active) return;
        if (error instanceof ApiError && error.status === 404) {
          setNotFound(true);
        } else {
          setLoadError(error instanceof Error ? error.message : String(error));
        }
      });
    return () => {
      active = false;
    };
  }, [id]);

  const reload = useCallback(async () => {
    try {
      setContact(await getContact(id));
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        setNotFound(true);
      } else {
        setLoadError(error instanceof Error ? error.message : String(error));
      }
    }
  }, [id]);

  const back = <ActionButton label="Back" onPress={() => router.back()} />;

  if (notFound) {
    return (
      <SafeAreaView style={styles.screen}>
        {back}
        <Text>{NOT_FOUND_TEXT}</Text>
      </SafeAreaView>
    );
  }

  if (loadError !== null) {
    return (
      <SafeAreaView style={styles.screen}>
        {back}
        <Text>{loadError}</Text>
      </SafeAreaView>
    );
  }

  if (!contact) {
    return <SafeAreaView style={styles.screen}>{back}</SafeAreaView>;
  }

  const startEditing = () => {
    setValue(toValue(contact));
    setFormError(null);
    setEditing(true);
  };

  const cancelEditing = () => {
    setEditing(false);
    setValue(null);
    setFormError(null);
  };

  const save = async () => {
    if (!value || saving) return;
    if (value.name.trim().length === 0) {
      setFormError('A name is needed.');
      return;
    }
    const changes = buildChanges(contact, value);
    if (Object.keys(changes).length === 0) {
      cancelEditing();
      return;
    }
    setSaving(true);
    setFormError(null);
    try {
      const saved = await updateContact(id, changes);
      setContact(saved);
      setEditing(false);
      setValue(null);
    } catch (error) {
      if (error instanceof ApiError) {
        if (error.status === 403 || error.status === 404) {
          setFormError(error.detail);
          await reload();
        } else {
          setFormError(error.status !== undefined ? error.detail : error.message);
        }
      } else {
        setFormError(error instanceof Error ? error.message : String(error));
      }
    } finally {
      setSaving(false);
    }
  };

  const confirmDelete = () => {
    Alert.alert('Delete contact', `Delete "${contact.name}"?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: () => {
          deleteContact(id)
            .then(() => router.back())
            .catch((error: unknown) => {
              if (error instanceof ApiError && error.status === 404) {
                router.back();
              } else if (error instanceof ApiError) {
                setFormError(error.status !== undefined ? error.detail : error.message);
              } else {
                setFormError(error instanceof Error ? error.message : String(error));
              }
            });
        },
      },
    ]);
  };

  if (editing && value) {
    return (
      <SafeAreaView style={styles.screen}>
        {back}
        <ScrollView contentContainerStyle={styles.content}>
          <Text accessibilityRole="header" style={styles.heading}>
            Edit contact
          </Text>
          <ContactFields value={value} onChange={setValue} />
          {formError !== null && <Text style={styles.error}>{formError}</Text>}
          <View style={styles.row}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Save"
              onPress={save}
              style={styles.primary}
            >
              <Text style={styles.primaryText}>Save</Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Cancel"
              onPress={cancelEditing}
              style={styles.secondary}
            >
              <Text style={styles.secondaryText}>Cancel</Text>
            </Pressable>
          </View>
        </ScrollView>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.screen}>
      {back}
      <ScrollView contentContainerStyle={styles.content}>
        <Text accessibilityRole="header" style={styles.heading}>
          {contact.name}
        </Text>
        <Text>{`Kind: ${contact.kind}`}</Text>
        <Text>{contact.project_name ?? 'Personal'}</Text>
        {contact.organisation.trim().length > 0 && <Text>{contact.organisation}</Text>}
        {contact.job_title.trim().length > 0 && <Text>{contact.job_title}</Text>}
        {contact.tags.length > 0 && <Text>{`Tags: ${contact.tags.join(', ')}`}</Text>}
        {contact.notes.trim().length > 0 && <Text>{contact.notes}</Text>}

        {contact.details.map((detail, index) => {
          const text =
            detail.label.trim().length > 0 ? `${detail.label}: ${detail.value}` : detail.value;
          if (detail.kind === 'address') {
            return <Text key={index}>{text}</Text>;
          }
          return (
            <Pressable
              key={index}
              accessibilityRole="link"
              accessibilityLabel={`Open ${detail.kind} ${detail.value}`}
              onPress={() => openLink(linkFor(detail))}
            >
              <Text style={styles.link}>{text}</Text>
            </Pressable>
          );
        })}

        {contact.tasks.length > 0 && <Text style={styles.section}>Linked tasks</Text>}
        {contact.tasks.map((task) => (
          <Pressable
            key={`task-${task.id}`}
            accessibilityRole="button"
            accessibilityLabel={`Open task ${task.title}`}
            onPress={() => router.push(`/project/${task.project_id}/task/${task.id}`)}
          >
            <Text style={styles.link}>{task.title}</Text>
          </Pressable>
        ))}

        {contact.linked_notes.length > 0 && <Text style={styles.section}>Linked notes</Text>}
        {contact.linked_notes.map((note) => (
          <Pressable
            key={`note-${note.id}`}
            accessibilityRole="button"
            accessibilityLabel={`Open note ${note.title}`}
            onPress={() => router.push(`/note/${note.id}`)}
          >
            <Text style={styles.link}>{note.title}</Text>
          </Pressable>
        ))}

        {formError !== null && <Text style={styles.error}>{formError}</Text>}

        {contact.can_edit && (
          <View style={styles.row}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Edit"
              onPress={startEditing}
              style={styles.primary}
            >
              <Text style={styles.primaryText}>Edit</Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Delete contact"
              onPress={confirmDelete}
              style={styles.danger}
            >
              <Text style={styles.dangerText}>Delete contact</Text>
            </Pressable>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, padding: 16, gap: 12 },
  content: { gap: 10, paddingBottom: 24 },
  heading: { fontSize: 22, fontWeight: 'bold' },
  section: { fontSize: 16, fontWeight: 'bold', marginTop: 8 },
  link: { color: '#2563eb' },
  error: { color: '#b91c1c' },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  primary: {
    backgroundColor: '#2563eb',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  primaryText: { color: '#ffffff', fontWeight: 'bold' },
  secondary: {
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#2563eb',
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  secondaryText: { color: '#2563eb' },
  danger: {
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#b91c1c',
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  dangerText: { color: '#b91c1c' },
});