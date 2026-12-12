import { useCallback, useEffect, useState } from 'react';
import { Alert, Linking, Pressable, ScrollView, StyleSheet, Text } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { ApiError } from '../../http';
import { deleteNote, getNote, updateNote } from '../../notesApi';
import type { Note, NoteChanges } from '../../notesApi';
import { ActionButton } from '../../components/ActionButton';
import { NoteFields } from '../../components/NoteFields';
import type { NoteValue } from '../../components/NoteFields';

const NOT_FOUND = 'Note not found.';

function toValue(note: Note): NoteValue {
  return {
    kind: note.kind,
    title: note.title,
    body: note.body,
    url: note.url ?? '',
    author: note.author,
    tags: note.tags.join(', '),
  };
}

function splitTags(text: string): string[] {
  return text
    .split(',')
    .map((tag) => tag.trim())
    .filter((tag) => tag.length > 0);
}

function sameList(a: string[], b: string[]): boolean {
  return a.length === b.length && a.every((item, index) => item === b[index]);
}

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export default function NoteDetail() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id;
  const id = Number(rawId);

  const [note, setNote] = useState<Note | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState<NoteValue | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const loaded = await getNote(id);
      setNote(loaded);
      setLoadError(null);
      return true;
    } catch (error) {
      setNote(null);
      setLoadError(error instanceof ApiError && error.status === 404 ? NOT_FOUND : messageOf(error));
      return false;
    }
  }, [id]);

  useEffect(() => {
    void load();
  }, [load]);

  const startEditing = () => {
    if (!note) return;
    setValue(toValue(note));
    setFormError(null);
    setEditing(true);
  };

  const cancelEditing = () => {
    setEditing(false);
    setFormError(null);
  };

  const save = async () => {
    if (!note || !value) return;
    if (value.title.trim().length === 0) {
      setFormError('A title is needed.');
      return;
    }

    const changes: NoteChanges = {};
    const title = value.title.trim();
    const author = value.author.trim();
    const url = value.url.trim().length === 0 ? null : value.url.trim();
    const tags = splitTags(value.tags);
    if (title !== note.title) changes.title = title;
    if (value.kind !== note.kind) changes.kind = value.kind;
    if (value.body !== note.body) changes.body = value.body;
    if (author !== note.author) changes.author = author;
    if (url !== note.url) changes.url = url;
    if (!sameList(tags, note.tags)) changes.tags = tags;

    if (Object.keys(changes).length === 0) {
      setEditing(false);
      setFormError(null);
      return;
    }

    try {
      const saved = await updateNote(id, changes);
      setNote(saved);
      setEditing(false);
      setFormError(null);
    } catch (error) {
      if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
        setFormError(error.detail);
        await load();
      } else if (error instanceof ApiError && error.status !== undefined) {
        setFormError(error.detail);
      } else {
        setFormError(messageOf(error));
      }
    }
  };

  const confirmDelete = () => {
    if (!note) return;
    Alert.alert('Delete note', `Delete "${note.title}"?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          try {
            await deleteNote(id);
            router.back();
          } catch (error) {
            if (error instanceof ApiError && error.status === 404) {
              router.back();
            } else if (error instanceof ApiError && error.status !== undefined) {
              setFormError(error.detail);
            } else {
              setFormError(messageOf(error));
            }
          }
        },
      },
    ]);
  };

  const openUrl = (url: string) => {
    Linking.openURL(url).catch(() => undefined);
  };

  const back = <ActionButton label="Back" onPress={() => router.back()} />;

  if (loadError !== null && note === null) {
    return (
      <ScrollView contentContainerStyle={styles.content}>
        {back}
        <Text style={styles.error}>{loadError}</Text>
        {formError !== null && <Text style={styles.error}>{formError}</Text>}
      </ScrollView>
    );
  }

  if (note === null) {
    return (
      <ScrollView contentContainerStyle={styles.content}>{back}</ScrollView>
    );
  }

  if (editing && value) {
    return (
      <ScrollView contentContainerStyle={styles.content}>
        {back}
        <Text accessibilityRole="header" style={styles.title}>
          Edit note
        </Text>
        <NoteFields value={value} onChange={setValue} />
        {formError !== null && <Text style={styles.error}>{formError}</Text>}
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Save"
          onPress={() => void save()}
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
      </ScrollView>
    );
  }

  return (
    <ScrollView contentContainerStyle={styles.content}>
      {back}
      <Text accessibilityRole="header" style={styles.title}>
        {note.title}
      </Text>
      <Text>{`Kind: ${note.kind}`}</Text>
      <Text>{note.project_name ?? 'Personal'}</Text>
      {note.author.trim().length > 0 && <Text>{`By ${note.author}`}</Text>}
      {note.tags.length > 0 && <Text>{`Tags: ${note.tags.join(', ')}`}</Text>}
      {note.url !== null && note.url.length > 0 && (
        <Pressable
          accessibilityRole="link"
          accessibilityLabel="Open link"
          onPress={() => openUrl(note.url as string)}
        >
          <Text style={styles.link}>{note.url}</Text>
        </Pressable>
      )}
      <Text style={styles.bodyText}>{note.body}</Text>
      {formError !== null && <Text style={styles.error}>{formError}</Text>}
      {note.can_edit && (
        <>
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
            accessibilityLabel="Delete note"
            onPress={confirmDelete}
            style={styles.danger}
          >
            <Text style={styles.primaryText}>Delete note</Text>
          </Pressable>
        </>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: {
    padding: 16,
    gap: 12,
  },
  title: {
    fontSize: 22,
    fontWeight: 'bold',
  },
  bodyText: {
    fontSize: 16,
  },
  link: {
    color: '#2563eb',
    textDecorationLine: 'underline',
  },
  error: {
    color: '#b91c1c',
  },
  primary: {
    alignSelf: 'flex-start',
    backgroundColor: '#2563eb',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  primaryText: {
    color: '#ffffff',
    fontWeight: 'bold',
  },
  danger: {
    alignSelf: 'flex-start',
    backgroundColor: '#b91c1c',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  secondary: {
    alignSelf: 'flex-start',
    borderColor: '#9ca3af',
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  secondaryText: {
    color: '#111827',
  },
});