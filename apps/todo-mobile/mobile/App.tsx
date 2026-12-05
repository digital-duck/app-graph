import { StatusBar } from 'expo-status-bar';
import { useCallback, useEffect, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';

import { createTodo, deleteTodo, listTodos, setCompleted, Todo } from './src/api';

export default function App() {
  const [todos, setTodos] = useState<Todo[]>([]);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      setTodos(await listTodos());
      setError('');
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // Run a change on the server, then reload the list from it.
  const change = async (action: () => Promise<unknown>) => {
    try {
      await action();
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const add = () => {
    const text = title.trim();
    if (!text) return;
    change(async () => {
      await createTodo(text);
      setTitle('');
    });
  };

  return (
    <SafeAreaProvider>
      <SafeAreaView style={styles.screen}>
        <StatusBar style="dark" />
        <Text style={styles.heading}>Todos</Text>

        <View style={styles.inputRow}>
          <TextInput
            style={styles.input}
            value={title}
            onChangeText={setTitle}
            onSubmitEditing={add}
            placeholder="What needs doing?"
            placeholderTextColor="#888"
            returnKeyType="done"
          />
          <Pressable style={styles.addButton} onPress={add} accessibilityRole="button">
            <Text style={styles.addText}>Add</Text>
          </Pressable>
        </View>

        {error ? (
          <Pressable onPress={refresh}>
            <Text style={styles.error}>{error}{'\n'}Tap to retry.</Text>
          </Pressable>
        ) : null}

        <FlatList
          data={todos}
          keyExtractor={(todo) => String(todo.id)}
          refreshing={loading}
          onRefresh={refresh}
          ListEmptyComponent={loading || error ? undefined : <Text style={styles.empty}>Nothing to do.</Text>}
          renderItem={({ item }) => (
            <View style={styles.row}>
              <Pressable
                style={styles.rowMain}
                onPress={() => change(() => setCompleted(item.id, !item.completed))}
                accessibilityRole="checkbox"
                accessibilityState={{ checked: item.completed }}
              >
                <Text style={styles.check}>{item.completed ? '☑' : '☐'}</Text>
                <Text style={[styles.title, item.completed && styles.done]}>{item.title}</Text>
              </Pressable>
              <Pressable
                style={styles.delete}
                onPress={() => change(() => deleteTodo(item.id))}
                accessibilityRole="button"
                accessibilityLabel={`Delete ${item.title}`}
              >
                <Text style={styles.deleteText}>✕</Text>
              </Pressable>
            </View>
          )}
        />
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#fff', paddingHorizontal: 16 },
  heading: { fontSize: 28, fontWeight: '700', marginVertical: 12 },
  inputRow: { flexDirection: 'row', gap: 8, marginBottom: 12 },
  input: { flex: 1, borderWidth: 1, borderColor: '#ccc', borderRadius: 8, padding: 12, fontSize: 16, color: '#111' },
  addButton: { backgroundColor: '#2563eb', borderRadius: 8, paddingHorizontal: 18, justifyContent: 'center' },
  addText: { color: '#fff', fontWeight: '600' },
  error: { color: '#b91c1c', marginBottom: 12 },
  empty: { color: '#666', textAlign: 'center', marginTop: 32 },
  row: { flexDirection: 'row', alignItems: 'center', borderBottomWidth: 1, borderBottomColor: '#eee' },
  rowMain: { flex: 1, flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 14 },
  check: { fontSize: 22 },
  title: { flex: 1, fontSize: 16, color: '#111' },
  done: { textDecorationLine: 'line-through', color: '#888' },
  delete: { padding: 12 },
  deleteText: { fontSize: 18, color: '#b91c1c' },
});
