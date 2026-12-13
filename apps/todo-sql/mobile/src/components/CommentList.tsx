import { useCallback, useEffect, useState } from 'react';
import type { ReactElement } from 'react';
import { Alert, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import type { Comment, CommentTarget } from '../commentsApi';
import { addComment, deleteComment, listComments } from '../commentsApi';
import { ApiError } from '../http';

function failureText(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return String(error);
}

function needsReload(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 403 || error.status === 404);
}

export function CommentList(props: { target: CommentTarget }): ReactElement {
  const { target } = props;
  const [canWrite, setCanWrite] = useState(false);
  const [items, setItems] = useState<Comment[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [boxVisible, setBoxVisible] = useState(false);
  const [text, setText] = useState('');
  const [needed, setNeeded] = useState(false);

  const load = useCallback(async (): Promise<void> => {
    try {
      const result = await listComments(target);
      setCanWrite(result.can_write);
      setItems(result.items);
      setLoadError(null);
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : String(error));
    }
  }, [target]);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const result = await listComments(target);
        if (!active) return;
        setCanWrite(result.can_write);
        setItems(result.items);
        setLoadError(null);
      } catch (error) {
        if (!active) return;
        setLoadError(error instanceof Error ? error.message : String(error));
      }
    })();
    return () => {
      active = false;
    };
  }, [target]);

  const post = async (): Promise<void> => {
    const trimmed = text.trim();
    if (trimmed.length === 0) {
      setActionError(null);
      setNeeded(true);
      return;
    }
    setNeeded(false);
    setActionError(null);
    try {
      const created = await addComment(target, trimmed);
      setItems((current) => [...current, created]);
      setText('');
      setBoxVisible(false);
    } catch (error) {
      if (needsReload(error)) {
        await load();
      }
      setActionError(failureText(error));
    }
  };

  const remove = async (id: number): Promise<void> => {
    setActionError(null);
    try {
      await deleteComment(target, id);
      setItems((current) => current.filter((item) => item.id !== id));
    } catch (error) {
      if (needsReload(error)) {
        await load();
      }
      setActionError(failureText(error));
    }
  };

  const confirmDelete = (id: number): void => {
    Alert.alert('Delete comment', 'Delete this comment?', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => void remove(id) },
    ]);
  };

  const cancel = (): void => {
    setBoxVisible(false);
    setText('');
    setNeeded(false);
  };

  return (
    <View style={styles.container}>
      <View style={styles.headerRow}>
        <Text accessibilityRole="header" style={styles.heading}>
          Comments
        </Text>
        {canWrite && loadError === null ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Add comment"
            onPress={() => setBoxVisible((visible) => !visible)}
            style={styles.addButton}
          >
            <Text style={styles.addText}>+</Text>
          </Pressable>
        ) : null}
      </View>

      {loadError !== null ? <Text style={styles.error}>{loadError}</Text> : null}

      {canWrite && boxVisible ? (
        <View style={styles.writeBox}>
          <TextInput
            multiline
            placeholder="Write a comment"
            accessibilityLabel="Comment"
            value={text}
            onChangeText={setText}
            style={styles.input}
          />
          <View style={styles.actions}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Post comment"
              onPress={() => void post()}
              style={styles.button}
            >
              <Text style={styles.buttonText}>Post</Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Cancel comment"
              onPress={cancel}
              style={styles.button}
            >
              <Text style={styles.buttonText}>Cancel</Text>
            </Pressable>
          </View>
          {needed ? <Text style={styles.error}>A comment is needed.</Text> : null}
        </View>
      ) : null}

      {actionError !== null ? <Text style={styles.error}>{actionError}</Text> : null}

      {loadError === null && items.length === 0 && actionError === null ? (
        <Text style={styles.empty}>No comments yet.</Text>
      ) : null}

      {loadError === null
        ? items.map((item) => (
            <View key={item.id} style={styles.comment}>
              <Text style={styles.author}>{item.author_email}</Text>
              <Text style={styles.date}>{item.created_at.slice(0, 10)}</Text>
              <Text style={styles.body}>{item.body}</Text>
              {item.can_delete ? (
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel={`Delete comment by ${item.author_email}`}
                  onPress={() => confirmDelete(item.id)}
                  style={styles.deleteButton}
                >
                  <Text style={styles.deleteText}>Delete</Text>
                </Pressable>
              ) : null}
            </View>
          ))
        : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { padding: 12 },
  headerRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  heading: { fontSize: 18, fontWeight: '600' },
  addButton: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#2563eb',
    alignItems: 'center',
    justifyContent: 'center',
  },
  addText: { color: '#ffffff', fontSize: 20, lineHeight: 22 },
  writeBox: { marginTop: 12 },
  input: {
    minHeight: 72,
    borderWidth: 1,
    borderColor: '#cbd5e1',
    borderRadius: 8,
    padding: 8,
    textAlignVertical: 'top',
  },
  actions: { flexDirection: 'row', marginTop: 8, gap: 8 },
  button: {
    paddingVertical: 8,
    paddingHorizontal: 14,
    borderRadius: 8,
    backgroundColor: '#e2e8f0',
  },
  buttonText: { fontWeight: '500' },
  error: { color: '#b91c1c', marginTop: 8 },
  empty: { color: '#64748b', marginTop: 12 },
  comment: {
    marginTop: 12,
    paddingBottom: 12,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#cbd5e1',
  },
  author: { fontWeight: '600' },
  date: { color: '#64748b', fontSize: 12 },
  body: { marginTop: 4 },
  deleteButton: { alignSelf: 'flex-start', marginTop: 6 },
  deleteText: { color: '#b91c1c' },
});