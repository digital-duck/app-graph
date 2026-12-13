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

function loadFailureText(error: unknown): string {
  if (error instanceof ApiError && error.status === 404) {
    return NOT_FOUND;
  }
  return error instanceof Error ? error.message : String(error);
}

function actionFailureText(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message;
  }
  return error instanceof Error ? error.message : String(error);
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

function splitTags(text: string): string[] {
  return text
    .split(',')
    .map((tag) => tag.trim())
    .filter((tag) => tag.length > 0);
}

function sameList(a: string[], b: string[]): boolean {
  return a.length === b.length && a.every((item, index) => item === b[index]);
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
  const [actionError, setActionError] = useState<string | null>(null);

  const target = useMemo(() => ({ type: 'note' as const, noteId: id }), [id]);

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

  const reload = useCallback(async (): Promise<void> => {
    try {
      const loaded = await getNote(id);
      setNote(loaded);
    } catch (error) {
      setNote(null);
      setLoadError(loadFailureText(error));
    }
  }, [id]);

  const startEditing = (current: Note): void => {
    setValue(toValue(current));
    setActionError(null);
    setEditing(true);
  };

  const cancelEditing = (): void => {
    setEditing(false);
    setValue(null);
    setActionError(null);
  };

  const save = async (current: Note, typed: NoteValue): Promise<void> => {
    const title = typed.title.trim();
    if (title.length === 0) {
      setActionError('A title is needed.');
      return;
    }
    const body = typed.body.trim();
    const author = typed.author.trim();
    const urlText = typed.url.trim();
    const url = urlText.length === 0 ? null : urlText;
    const tags = splitTags(typed.tags);

    const changes: NoteChanges = {};
    if (title !== current.title) changes.title = title;
    if (typed.kind !== current.kind) changes.kind = typed.kind;
    if (body !== current.body) changes.body = body;
    if (author !== current.author) changes.author = author;
    if (url !== current.url) changes.url = url;
    if (!sameList(tags, current.tags)) changes.tags = tags;

    if (Object.keys(changes).length === 0) {
      cancelEditing();
      return;
    }

    setActionError(null);
    try {
      const saved = await updateNote(id, changes);
      setNote(saved);
      setEditing(false);
      setValue(null);
    } catch (error) {
      setActionError(actionFailureText(error));
      if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
        await reload();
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
      setActionError(actionFailureText(error));
    }
  };

  const confirmDelete = (current: Note): void => {
    Alert.alert('Delete note', `Delete "${current.title}"?`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => void remove() },
    ]);
  };

  const openUrl = (url: string): void => {
    Linking.openURL(url).catch(() => undefined);
  };

  const renderEditing = (current: Note, typed: NoteValue) => (
    <View style={styles.section}>
      <Text accessibilityRole="header" style={styles.title}>
        Edit note
      </Text>
      <NoteFields value={typed} onChange={setValue} />
      <View style={styles.row}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Save"
          onPress={() => void save(current, typed)}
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
      {actionError !== null ? <Text style={styles.error}>{actionError}</Text> : null}
    </View>
  );

  const renderReading = (current: Note) => (
    <View style={styles.section}>
      <Text accessibilityRole="header" style={styles.title}>
        {current.title}
      </Text>
      <Text style={styles.meta}>{`Kind: ${current.kind}`}</Text>
      <Text style={styles.meta}>{current.project_name ?? 'Personal'}</Text>
      {current.author.trim().length > 0 ? (
        <Text style={styles.meta}>{`By ${current.author}`}</Text>
      ) : null}
      {current.tags.length > 0 ? (
        <Text style={styles.meta}>{`Tags: ${current.tags.join(', ')}`}</Text>
      ) : null}
      {current.url ? (
        <Pressable
          accessibilityRole="link"
          accessibilityLabel="Open link"
          onPress={() => openUrl(current.url as string)}
        >
          <Text style={styles.link}>{current.url}</Text>
        </Pressable>
      ) : null}
      <Text style={styles.bodyText}>{current.body}</Text>
      {actionError !== null ? <Text style={styles.error}>{actionError}</Text> : null}
      {current.can_edit ? (
        <View style={styles.row}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Edit"
            onPress={() => startEditing(current)}
            style={styles.primary}
          >
            <Text style={styles.primaryText}>Edit</Text>
          </Pressable>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Delete note"
            onPress={() => confirmDelete(current)}
            style={styles.danger}
          >
            <Text style={styles.dangerText}>Delete note</Text>
          </Pressable>
        </View>
      ) : null}
      <CommentList target={target} />
      <ContactLinks target={target} />
    </View>
  );

  return (
    <ScrollView contentContainerStyle={styles.content}>
      <ActionButton label="Back" onPress={() => router.back()} />
      {loadError !== null ? <Text style={styles.error}>{loadError}</Text> : null}
      {note !== null && editing && value !== null ? renderEditing(note, value) : null}
      {note !== null && !editing ? renderReading(note) : null}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: {
    padding: 16,
    gap: 12,
  },
  section: {
    gap: 8,
  },
  title: {
    fontSize: 22,
    fontWeight: 'bold',
    color: '#111827',
  },
  meta: {
    fontSize: 14,
    color: '#4b5563',
  },
  bodyText: {
    fontSize: 16,
    color: '#111827',
  },
  link: {
    color: '#2563eb',
    textDecorationLine: 'underline',
  },
  row: {
    flexDirection: 'row',
    gap: 8,
  },
  primary: {
    backgroundColor: '#2563eb',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  primaryText: {
    color: '#ffffff',
    fontWeight: 'bold',
  },
  secondary: {
    borderWidth: 1,
    borderColor: '#9ca3af',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  secondaryText: {
    color: '#111827',
  },
  danger: {
    borderWidth: 1,
    borderColor: '#b91c1c',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  dangerText: {
    color: '#b91c1c',
  },
  error: {
    color: '#b91c1c',
  },
});