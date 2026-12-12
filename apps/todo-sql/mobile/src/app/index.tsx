// src/app/tasks.tsx
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert,
  FlatList,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '../auth';
import { ApiError } from '../http';
import {
  createPersonalTask,
  deletePersonalTask,
  listPersonalTasks,
  setTaskStatus,
  sortTasks,
  type Task,
} from '../tasksApi';

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && error.status === 404;
}

export default function Tasks() {
  const { signOut } = useAuth();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [title, setTitle] = useState('');
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const load = useCallback(async () => {
    try {
      const result = await listPersonalTasks();
      if (!mounted.current) return;
      setTasks(result);
      setError(null);
      setLoaded(true);
    } catch (e) {
      if (mounted.current) setError(errorMessage(e));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    await load();
    if (mounted.current) setRefreshing(false);
  }, [load]);

  const add = useCallback(async () => {
    const trimmed = title.trim();
    if (trimmed.length === 0) return;
    try {
      const created = await createPersonalTask(trimmed);
      if (!mounted.current) return;
      setTasks((current) => sortTasks([...current, created]));
      setTitle('');
      setError(null);
    } catch (e) {
      if (mounted.current) setError(errorMessage(e));
    }
  }, [title]);

  const toggle = useCallback(async (task: Task) => {
    const next = task.status === 'done' ? 'backlog' : 'done';
    try {
      const updated = await setTaskStatus(task.id, next);
      if (!mounted.current) return;
      setTasks((current) =>
        sortTasks(current.map((t) => (t.id === task.id ? updated : t))),
      );
      setError(null);
    } catch (e) {
      if (!mounted.current) return;
      if (isNotFound(e)) {
        setTasks((current) => current.filter((t) => t.id !== task.id));
      } else {
        setError(errorMessage(e));
      }
    }
  }, []);

  const remove = useCallback(async (task: Task) => {
    try {
      await deletePersonalTask(task.id);
      if (!mounted.current) return;
      setTasks((current) => current.filter((t) => t.id !== task.id));
      setError(null);
    } catch (e) {
      if (!mounted.current) return;
      if (isNotFound(e)) {
        setTasks((current) => current.filter((t) => t.id !== task.id));
      } else {
        setError(errorMessage(e));
      }
    }
  }, []);

  const confirmDelete = useCallback(
    (task: Task) => {
      Alert.alert('Delete task', `Delete "${task.title}"?`, [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete',
          style: 'destructive',
          onPress: () => {
            void remove(task);
          },
        },
      ]);
    },
    [remove],
  );

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.heading}>My tasks</Text>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Sign out"
          onPress={() => {
            void signOut();
          }}
          style={styles.signOut}
        >
          <Text style={styles.signOutText}>Sign out</Text>
        </Pressable>
      </View>

      <View style={styles.addRow}>
        <TextInput
          style={styles.input}
          placeholder="What needs doing?"
          value={title}
          onChangeText={setTitle}
          onSubmitEditing={() => {
            void add();
          }}
          returnKeyType="done"
        />
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Add"
          onPress={() => {
            void add();
          }}
          style={styles.addButton}
        >
          <Text style={styles.addButtonText}>Add</Text>
        </Pressable>
      </View>

      {error !== null && <Text style={styles.error}>{error}</Text>}

      <FlatList
        testID="task-list"
        data={tasks}
        keyExtractor={(task) => String(task.id)}
        refreshing={refreshing}
        onRefresh={() => {
          void refresh();
        }}
        ListEmptyComponent={
          loaded && error === null ? (
            <Text style={styles.empty}>No tasks yet. Add one above.</Text>
          ) : undefined
        }
        renderItem={({ item }) => {
          const done = item.status === 'done';
          return (
            <View style={styles.row}>
              <Pressable
                accessibilityRole="checkbox"
                accessibilityState={{ checked: done }}
                accessibilityLabel={item.title}
                onPress={() => {
                  void toggle(item);
                }}
                style={styles.rowMain}
              >
                <Text style={styles.box}>{done ? '☑' : '☐'}</Text>
                <View style={styles.rowText}>
                  <Text style={[styles.title, done && styles.done]}>
                    {item.title}
                  </Text>
                  {item.due_date ? (
                    <Text style={styles.due}>Due {item.due_date}</Text>
                  ) : null}
                </View>
              </Pressable>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={`Delete ${item.title}`}
                onPress={() => confirmDelete(item)}
                style={styles.delete}
              >
                <Text style={styles.deleteText}>✕</Text>
              </Pressable>
            </View>
          );
        }}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 16, backgroundColor: '#fff' },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  heading: { fontSize: 24, fontWeight: '700' },
  signOut: { paddingVertical: 6, paddingHorizontal: 10 },
  signOutText: { color: '#2563eb', fontSize: 16 },
  addRow: { flexDirection: 'row', alignItems: 'center', marginBottom: 12 },
  input: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 16,
  },
  addButton: {
    marginLeft: 8,
    backgroundColor: '#2563eb',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  addButtonText: { color: '#fff', fontSize: 16, fontWeight: '600' },
  error: { color: '#b91c1c', marginBottom: 8 },
  empty: { color: '#666', textAlign: 'center', marginTop: 24 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 8,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#ddd',
  },
  rowMain: { flex: 1, flexDirection: 'row', alignItems: 'center' },
  box: { fontSize: 22, marginRight: 10 },
  rowText: { flex: 1 },
  title: { fontSize: 16 },
  done: { textDecorationLine: 'line-through', color: '#888' },
  due: { fontSize: 13, color: '#666', marginTop: 2 },
  delete: { padding: 8 },
  deleteText: { fontSize: 18, color: '#b91c1c' },
});