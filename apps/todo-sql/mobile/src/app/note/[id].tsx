import { useEffect, useState } from 'react';
import { Alert, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { ApiError } from '../../http';
import { deleteNote, getNote, updateNote } from '../../notesApi';
import type { Note, NoteChanges } from '../../notesApi';
import { NoteFields } from '../../components/NoteFields';
import type { NoteValue } from '../../components/NoteFields';

const NOT_FOUND = 'Note not found.';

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

function loadMessage(error: unknown): string {
  if (error instanceof ApiError && error.status === 404) return NOT_FOUND;
  return error instanceof Error ? error.message : String(error);
}

function saveMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message;
  }
  return error instanceof Error ? error.message : String(error);
}

export default function NoteDetail() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const id = Number(Array.isArray(params.id) ? params.id[0] : params.id);

  const [note, setNote] = useState<Note | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState<NoteValue | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setLoadError(null);
    getNote(id)
      .then((loaded) => {
        if (!cancelled) setNote(loaded);
      })
      .catch((error: unknown) => {
        if (!cancelled) setLoadError(loadMessage(error));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  const reload = async () => {
    try {
      const loaded = await getNote(id);
      setNote(loaded);
      if (!loaded.can_edit) setEditing(false);
    } catch (error) {
      setNote(null);
      setLoadError(loadMessage(error));
    }
  };

  const startEditing = () => {
    if (!note) return;
    setValue(toValue(note));
    setActionError(null);
    setEditing(true);
  };

  const cancelEditing = () => {
    setActionError(null);
    setEditing(false);
  };

  const save = async () => {
    if (!note || !value || busy) return;
    const title = value.title.trim();
    if (title.length === 0) {
      setActionError('A title is needed.');
      return;
    }

    const changes: NoteChanges = {};
    if (title !== note.title) changes.title = title;
    if (value.kind !== note.kind) changes.kind = value.kind;
    const body = value.body.trim();
    if (body !== note.body) changes.body = body;
    const author = value.author.trim();
    if (author !== note.author) changes.author = author;
    const trimmedUrl = value.url.trim();
    const url = trimmedUrl.length === 0 ? null : trimmedUrl;
    if (url !== note.url) changes.url = url;
    const tags = parseTags(value.tags);
    if (!sameList(tags, note.tags)) changes.tags = tags;

    if (Object.keys(changes).length === 0) {
      setActionError(null);
      setEditing(false);
      return;
    }

    setBusy(true);
    setActionError(null);
    try {
      const saved = await updateNote(id, changes);
      setNote(saved);
      setEditing(false);
    } catch (error) {
      setActionError(saveMessage(error));
      if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
        await reload();
      }
    } finally {
      setBusy(false);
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
            } else {
              setActionError(saveMessage(error));
            }
          }
        },
      },
    ]);
  };

  const openUrl = (url: string) => {
    Linking.openURL(url).catch(() => {});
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

  const renderBody = () => {
    if (loading) return null;
    if (loadError !== null) return <Text style={styles.error}>{loadError}</Text>;
    if (!note) return null;

    if (editing && value) {
      return (
        <View style={styles.section}>
          <Text accessibilityRole="header" style={styles.title}>
            Edit note
          </Text>
          <NoteFields value={value} onChange={setValue} />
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
        </View>
      );
    }

    return (
      <View style={styles.section}>
        <Text accessibilityRole="header" style={styles.title}>
          {note.title}
        </Text>
        <Text>{`Kind: ${note.kind}`}</Text>
        <Text>{note.project_name ?? 'Personal'}</Text>
        {note.author.trim().length > 0 && <Text>{`By ${note.author}`}</Text>}
        {note.tags.length > 0 && <Text>{`Tags: ${note.tags.join(', ')}`}</Text>}
        {note.url !== null && note.url !== '' && (
          <Pressable
            accessibilityRole="link"
            accessibilityLabel="Open link"
            onPress={() => openUrl(note.url as string)}
          >
            <Text style={styles.link}>{note.url}</Text>
          </Pressable>
        )}
        <Text>{note.body}</Text>
        {actionError !== null && <Text style={styles.error}>{actionError}</Text>}
        {note.can_edit && (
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
              <Text style={styles.buttonText}>Delete note</Text>
            </Pressable>
          </View>
        )}
      </View>
    );
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>{backButton}</View>
      <ScrollView contentContainerStyle={styles.content}>{renderBody()}</ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  header: {
    padding: 16,
    alignItems: 'flex-start',
  },
  content: {
    padding: 16,
  },
  section: {
    gap: 12,
  },
  title: {
    fontSize: 22,
    fontWeight: '700',
  },
  row: {
    flexDirection: 'row',
    gap: 12,
  },
  button: {
    backgroundColor: '#2563eb',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  danger: {
    backgroundColor: '#dc2626',
  },
  buttonText: {
    color: '#ffffff',
    fontWeight: '600',
  },
  link: {
    color: '#2563eb',
    textDecorationLine: 'underline',
  },
  error: {
    color: '#dc2626',
  },
});