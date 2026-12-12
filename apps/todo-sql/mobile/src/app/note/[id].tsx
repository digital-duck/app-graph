import { useCallback, useEffect, useState } from 'react';
import { Alert, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { ApiError } from '../../http';
import { deleteNote, getNote, updateNote } from '../../notesApi';
import type { Note, NoteChanges } from '../../notesApi';
import * as labels from '../../labels';
import { NoteFields } from '../../components/NoteFields';
import type { NoteValue } from '../../components/NoteFields';

type LoadState = 'loading' | 'ready' | 'notFound' | 'failed';

function parseTags(text: string): string[] {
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

function buildChanges(note: Note, value: NoteValue): NoteChanges {
  const changes: NoteChanges = {};
  const title = value.title.trim();
  const body = value.body.trim();
  const author = value.author.trim();
  const url = value.url.trim() === '' ? null : value.url.trim();
  const tags = parseTags(value.tags);

  if (value.kind !== note.kind) changes.kind = value.kind;
  if (title !== note.title) changes.title = title;
  if (body !== note.body) changes.body = body;
  if (author !== note.author) changes.author = author;
  if (url !== note.url) changes.url = url;
  if (!sameList(tags, note.tags)) changes.tags = tags;
  return changes;
}

function describeError(error: unknown): string {
  if (error instanceof ApiError && error.status !== undefined) return error.detail;
  return error instanceof Error ? error.message : String(error);
}

export default function NoteDetail() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id;
  const id = Number(rawId);

  const [note, setNote] = useState<Note | null>(null);
  const [loadState, setLoadState] = useState<LoadState>('loading');
  const [loadMessage, setLoadMessage] = useState('');
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState<NoteValue | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const reload = useCallback(async () => {
    try {
      const loaded = await getNote(id);
      setNote(loaded);
      setLoadState('ready');
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        setLoadState('notFound');
      } else {
        setLoadMessage(error instanceof Error ? error.message : String(error));
        setLoadState('failed');
      }
    }
  }, [id]);

  useEffect(() => {
    let active = true;
    setLoadState('loading');
    getNote(id)
      .then((loaded) => {
        if (!active) return;
        setNote(loaded);
        setLoadState('ready');
      })
      .catch((error: unknown) => {
        if (!active) return;
        if (error instanceof ApiError && error.status === 404) {
          setLoadState('notFound');
        } else {
          setLoadMessage(error instanceof Error ? error.message : String(error));
          setLoadState('failed');
        }
      });
    return () => {
      active = false;
    };
  }, [id]);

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
    if (!note || !value || saving) return;
    if (value.title.trim() === '') {
      setFormError('A title is needed.');
      return;
    }
    const changes = buildChanges(note, value);
    if (Object.keys(changes).length === 0) {
      setFormError(null);
      setEditing(false);
      return;
    }
    setSaving(true);
    setFormError(null);
    try {
      const saved = await updateNote(id, changes);
      setNote(saved);
      setEditing(false);
    } catch (error) {
      setFormError(describeError(error));
      if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
        setEditing(false);
        await reload();
      }
    } finally {
      setSaving(false);
    }
  };

  const remove = async () => {
    try {
      await deleteNote(id);
      router.back();
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        router.back();
      } else {
        setFormError(describeError(error));
      }
    }
  };

  const confirmDelete = () => {
    if (!note) return;
    Alert.alert('Delete note', `Delete "${note.title}"?`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => void remove() },
    ]);
  };

  const openLink = (url: string) => {
    Linking.openURL(url).catch(() => {});
  };

  const renderBody = () => {
    if (loadState === 'loading') return null;
    if (loadState === 'notFound') return <Text style={styles.message}>Note not found.</Text>;
    if (loadState === 'failed') return <Text style={styles.message}>{loadMessage}</Text>;
    if (!note) return null;

    if (editing && value) {
      return (
        <View style={styles.section}>
          <Text accessibilityRole="header" style={styles.title}>
            Edit note
          </Text>
          <NoteFields value={value} onChange={setValue} />
          {formError ? <Text style={styles.error}>{formError}</Text> : null}
          <View style={styles.row}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Save"
              onPress={() => void save()}
              style={[styles.button, styles.primary]}
            >
              <Text style={styles.primaryText}>Save</Text>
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
      );
    }

    return (
      <View style={styles.section}>
        <Text accessibilityRole="header" style={styles.title}>
          {note.title}
        </Text>
        <Text style={styles.meta}>Kind: {note.kind}</Text>
        <Text style={styles.meta}>{note.project_name ?? 'Personal'}</Text>
        {note.author.trim() !== '' ? <Text style={styles.meta}>By {note.author}</Text> : null}
        {note.tags.length > 0 ? <Text style={styles.meta}>Tags: {note.tags.join(', ')}</Text> : null}
        <Text style={styles.meta}>Viewed {labels.today()}</Text>
        {note.url ? (
          <Pressable
            accessibilityRole="link"
            accessibilityLabel="Open link"
            onPress={() => openLink(note.url as string)}
          >
            <Text style={styles.link}>{note.url}</Text>
          </Pressable>
        ) : null}
        <Text style={styles.noteBody}>{note.body}</Text>
        {formError ? <Text style={styles.error}>{formError}</Text> : null}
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
              style={[styles.button, styles.danger]}
            >
              <Text style={styles.primaryText}>Delete note</Text>
            </Pressable>
          </View>
        ) : null}
      </View>
    );
  };

  return (
    <SafeAreaView style={styles.screen}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Back"
        onPress={() => router.back()}
        style={styles.back}
      >
        <Text style={styles.buttonText}>Back</Text>
      </Pressable>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        {renderBody()}
        {loadState !== 'ready' && formError ? <Text style={styles.error}>{formError}</Text> : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  back: {
    alignSelf: 'flex-start',
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  content: {
    padding: 16,
  },
  section: {
    gap: 10,
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
    color: '#111827',
  },
  meta: {
    fontSize: 14,
    color: '#4b5563',
  },
  noteBody: {
    fontSize: 16,
    color: '#111827',
  },
  link: {
    fontSize: 16,
    color: '#2563eb',
    textDecorationLine: 'underline',
  },
  message: {
    fontSize: 16,
    color: '#111827',
  },
  error: {
    color: '#b91c1c',
    fontSize: 14,
  },
  row: {
    flexDirection: 'row',
    gap: 12,
    marginTop: 8,
  },
  button: {
    borderWidth: 1,
    borderColor: '#9ca3af',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  buttonText: {
    fontSize: 16,
    color: '#111827',
  },
  primary: {
    backgroundColor: '#2563eb',
    borderColor: '#2563eb',
  },
  danger: {
    backgroundColor: '#b91c1c',
    borderColor: '#b91c1c',
  },
  primaryText: {
    fontSize: 16,
    color: '#ffffff',
  },
});