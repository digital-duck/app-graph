import { useCallback, useEffect, useState } from 'react';
import { Alert, FlatList, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import {
  ApiError, Task, createPersonalTask, deletePersonalTask, listPersonalTasks, setTaskStatus, sortTasks,
} from '../api';
import { useAuth } from '../auth';

const messageOf = (e: unknown): string => (e instanceof Error ? e.message : String(e));

export default function Tasks() {
  const { signOut } = useAuth();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [title, setTitle] = useState('');
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setRefreshing(true);
    try {
      setTasks(await listPersonalTasks());
      setError(null);
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setRefreshing(false);
      setLoaded(true);
    }
  }, []);

  useEffect(() => void load(), [load]);

  // The server is the source of truth: the list changes only after the server has accepted the change. A 404 means
  // the task is already gone (deleted elsewhere), so it leaves the list instead of showing an error.
  async function act(change: () => Promise<void>, id?: number) {
    try {
      await change();
      setError(null);
    } catch (e) {
      if (e instanceof ApiError && e.status === 404 && id !== undefined) {
        setTasks((list) => list.filter((t) => t.id !== id));
        setError(null);
      } else {
        setError(messageOf(e));
      }
    }
  }

  const add = () => {
    const text = title.trim();
    if (!text) return;
    void act(async () => {
      const created = await createPersonalTask(text);
      setTasks((list) => sortTasks([...list, created]));
      setTitle('');
    });
  };

  const toggle = (task: Task) =>
    act(async () => {
      const updated = await setTaskStatus(task.id, task.status === 'done' ? 'backlog' : 'done');
      setTasks((list) => sortTasks(list.map((t) => (t.id === updated.id ? updated : t))));
    }, task.id);

  const remove = (task: Task) =>
    Alert.alert('Delete task', `Delete "${task.title}"?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: () =>
          void act(async () => {
            await deletePersonalTask(task.id);
            setTasks((list) => list.filter((t) => t.id !== task.id));
          }, task.id),
      },
    ]);

  return (
    <SafeAreaView style={styles.screen}>
      <View style={styles.header}>
        <Text style={styles.title}>My tasks</Text>
        <Pressable onPress={signOut} accessibilityRole="button" accessibilityLabel="Sign out">
          <Text style={styles.link}>Sign out</Text>
        </Pressable>
      </View>
      <View style={styles.addRow}>
        <TextInput
          style={styles.input}
          placeholder="What needs doing?"
          value={title}
          onChangeText={setTitle}
          onSubmitEditing={add}
          returnKeyType="done"
        />
        <Pressable style={styles.addButton} onPress={add} accessibilityRole="button" accessibilityLabel="Add">
          <Text style={styles.addText}>Add</Text>
        </Pressable>
      </View>
      {error ? <Text style={styles.error}>{error}</Text> : null}
      <FlatList
        testID="task-list"
        data={tasks}
        keyExtractor={(t) => String(t.id)}
        refreshing={refreshing}
        onRefresh={load}
        ListEmptyComponent={loaded && !error ? <Text style={styles.empty}>No tasks yet. Add one above.</Text> : undefined}
        renderItem={({ item }) => (
          <View style={styles.row}>
            <Pressable
              style={styles.rowMain}
              onPress={() => toggle(item)}
              accessibilityRole="checkbox"
              accessibilityState={{ checked: item.status === 'done' }}
              accessibilityLabel={item.title}
            >
              <Text style={styles.box}>{item.status === 'done' ? '☑' : '☐'}</Text>
              <View style={styles.rowText}>
                <Text style={[styles.rowTitle, item.status === 'done' && styles.done]}>{item.title}</Text>
                {item.due_date ? <Text style={styles.due}>Due {item.due_date}</Text> : null}
              </View>
            </Pressable>
            <Pressable onPress={() => remove(item)} accessibilityRole="button" accessibilityLabel={`Delete ${item.title}`}>
              <Text style={styles.delete}>✕</Text>
            </Pressable>
          </View>
        )}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, padding: 16, backgroundColor: '#fff' },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 },
  title: { fontSize: 24, fontWeight: '600' },
  link: { color: '#2563eb', fontSize: 16 },
  addRow: { flexDirection: 'row', gap: 8, marginBottom: 8 },
  input: { flex: 1, borderWidth: 1, borderColor: '#ccc', borderRadius: 8, padding: 10, fontSize: 16 },
  addButton: { backgroundColor: '#2563eb', borderRadius: 8, paddingHorizontal: 16, justifyContent: 'center' },
  addText: { color: '#fff', fontWeight: '600' },
  error: { color: '#b91c1c', marginVertical: 8 },
  empty: { color: '#666', textAlign: 'center', marginTop: 32 },
  row: { flexDirection: 'row', alignItems: 'center', paddingVertical: 10, borderBottomWidth: StyleSheet.hairlineWidth, borderColor: '#ddd' },
  rowMain: { flex: 1, flexDirection: 'row', alignItems: 'center', gap: 10 },
  rowText: { flex: 1 },
  box: { fontSize: 22 },
  rowTitle: { fontSize: 16 },
  done: { textDecorationLine: 'line-through', color: '#888' },
  due: { fontSize: 12, color: '#666' },
  delete: { fontSize: 18, color: '#b91c1c', paddingHorizontal: 8 },
});
