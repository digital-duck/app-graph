import { useCallback, useEffect, useMemo, useState } from 'react';
import { Alert, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { ApiError } from '../../http';
import { deleteNote, getNote, updateNote } from '../../notesApi';
import type { Note, NoteChanges } from '../../notesApi';
import { ActionButton } from '../../components/ActionButton';
import { CommentList } from '../../components/CommentList';
import { ContactLinks } from '../../components/ContactLinks';
import { NoteFields } from '../../components/NoteFields';
import type { NoteValue } from '../../components/NoteFields';

const NOT_FOUND = 'Note not found.';

function splitTags(text: string): string[] {
  return text
    .split(',')
    .map((tag) => tag.trim())
    .filter((tag) => tag.length > 0);
}

function sameList(a: string[], b: string[]): boolean {
  return a.length === b.length && a.every((item, index) => item === b[index]);
}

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

function failureText(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message;
  }
  return error instanceof Error ? error.message : String(error);
}

function loadFailureText(error: unknown): string {
  if (error instanceof ApiError && error.status === 404) return NOT_FOUND;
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

  const target = useMemo(() => ({ type: 'note' as const, noteId: id }), [id]);

  const load = useCallback(async (): Promise<void> => {
    try {
      const loaded = await getNote(id);
      setNote(loaded);
      setLoadError(null);
    } catch (error) {
      setNote(null);
      setEditing(false);
      setLoadError(loadFailureText(error));
    }
  }, [id]);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const loaded = await getNote(id);
        if (!active) return;
        setNote(loaded);
        setLoadError(null);
      } catch (error) {
        if (!active) return;
        setLoadError(loadFailureText(error));
      }
    })();
    return () => {
      active = false;
    };
  }, [id]);

  const startEditing = (): void => {
    if (!note) return;
    setValue(toValue(note));
    setFormError(null);
    setEditing(true);
  };

  const cancelEditing = (): void => {
    setEditing(false);
    setFormError(null);
  };

  const save = async (): Promise<void> => {
    if (!note || !value) return;
    if (value.title.trim().length === 0) {
      setFormError('A title is needed.');
      return;
    }
    const changes: NoteChanges = {};
    const title = value.title.trim();
    const author = value.author.trim();
    const url = value.url.trim() === '' ? null : value.url.trim();
    const tags = splitTags(value.tags);
    if (title !== note.title) changes.title = title;
    if (value.kind !== note.kind) changes.kind = value.kind;
    if (value.body !== note.body) changes.body = value.body;
    if (author !== note.author) changes.author = author;
    if (url !== note.url) changes.url = url;
    if (!sameList(tags, note.tags)) changes.tags = tags;

    if (Object.keys(changes).length === 0) {
      setFormError(null);
      setEditing(false);
      return;
    }

    setFormError(null);
    try {
      const saved = await updateNote(id, changes);
      setNote(saved);
      setEditing(false);
    } catch (error) {
      setFormError(failureText(error));
      if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
        await load();
      }
    }
  };

  const remove = async (): Promise<void> => {
    try {
      await deleteNote(id);
      router.back();
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        router.back();
        return;
      }
      setFormError(failureText(error));
    }
  };

  const confirmDelete = (): void => {
    if (!note) return;
    Alert.alert('Delete note', `Delete "${note.title}"?`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => void remove() },
    ]);
  };

  const openUrl = (url: string): void => {
    Linking.openURL(url).catch(() => undefined);
  };

  return (
    <ScrollView contentContainerStyle={styles.content}>
      <ActionButton label="Back" onPress={() => router.back()} />
      {loadError !== null ? <Text style={styles.error}>{loadError}</Text> : null}
      {note !== null && !editing ? (
        <View style={styles.section}>
          <Text accessibilityRole="header" style={styles.title}>
            {note.title}
          </Text>
          <Text>{`Kind: ${note.kind}`}</Text>
          <Text>{note.project_name ?? 'Personal'}</Text>
          {note.author.trim() !== '' ? <Text>{`By ${note.author}`}</Text> : null}
          {note.tags.length > 0 ? <Text>{`Tags: ${note.tags.join(', ')}`}</Text> : null}
          {note.url ? (
            <Pressable
              accessibilityRole="link"
              accessibilityLabel="Open link"
              onPress={() => openUrl(note.url as string)}
            >
              <Text style={styles.link}>{note.url}</Text>
            </Pressable>
          ) : null}
          <Text>{note.body}</Text>
          {formError !== null ? <Text style={styles.error}>{formError}</Text> : null}
          {note.can_edit ? (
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
                accessibilityLabel="Delete note"
                onPress={confirmDelete}
                style={styles.button}
              >
                <Text style={styles.deleteText}>Delete note</Text>
              </Pressable>
            </View>
          ) : null}
          <CommentList target={target} />
          <ContactLinks target={target} />
        </View>
      ) : null}
      {note !== null && editing && value !== null ? (
        <View style={styles.section}>
          <Text accessibilityRole="header" style={styles.title}>
            Edit note
          </Text>
          <NoteFields value={value} onChange={setValue} />
          {formError !== null ? <Text style={styles.error}>{formError}</Text> : null}
          <View style={styles.row}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Save"
              onPress={() => void save()}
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
        </View>
      ) : null}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { padding: 16, gap: 12 },
  section: { gap: 8 },
  title: { fontSize: 22, fontWeight: 'bold' },
  link: { color: '#2563eb', textDecorationLine: 'underline' },
  error: { color: '#b91c1c' },
  row: { flexDirection: 'row', gap: 8 },
  button: {
    paddingVertical: 8,
    paddingHorizontal: 14,
    borderRadius: 8,
    backgroundColor: '#e2e8f0',
  },
  buttonText: { fontWeight: '500' },
  deleteText: { color: '#b91c1c', fontWeight: '500' },
});