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
import { useFocusEffect, useRouter } from 'expo-router';
import { useAuth } from '../auth';
import { ApiError } from '../http';
import { isOverdue, priorityName, STATUS_NAMES, STATUSES } from '../labels';
import {
  createPersonalTask,
  deletePersonalTask,
  listPersonalTasks,
  setTaskStatus,
  sortTasks,
  type Task,
  type TaskStatus,
} from '../tasksApi';

const SEARCH_DELAY_MS = 300;

const STATUS_OPTIONS: { label: string; value: TaskStatus | null }[] = [
  { label: 'All', value: null },
  ...STATUSES.map((value) => ({ label: STATUS_NAMES[value], value })),
];

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && error.status === 404;
}

export default function Tasks() {
  const router = useRouter();
  const { signOut } = useAuth();

  const [tasks, setTasks] = useState<Task[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [title, setTitle] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<TaskStatus | null>(null);
  const [showDone, setShowDone] = useState(false);
  const latestRequest = useRef(0);

  useEffect(() => {
    const timer = setTimeout(() => setSearch(searchInput), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const load = useCallback(async () => {
    const requestId = ++latestRequest.current;
    try {
      const result = await listPersonalTasks({
        q: search,
        status: status ?? undefined,
      });
      if (requestId !== latestRequest.current) return;
      setTasks(result);
      setLoaded(true);
      setError(null);
    } catch (e) {
      if (requestId !== latestRequest.current) return;
      setError(messageOf(e));
    }
  }, [search, status]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    try {
      await load();
    } finally {
      setRefreshing(false);
    }
  }, [load]);

  const addTask = async () => {
    const trimmed = title.trim();
    if (trimmed.length === 0) return;
    try {
      const created = await createPersonalTask(trimmed);
      setTasks((current) => sortTasks([...current, created]));
      setTitle('');
      setError(null);
    } catch (e) {
      setError(messageOf(e));
    }
  };

  const removeFromList = (id: number) =>
    setTasks((current) => current.filter((task) => task.id !== id));

  const toggleTask = async (task: Task) => {
    const next: TaskStatus = task.status === 'done' ? 'backlog' : 'done';
    try {
      const updated = await setTaskStatus(task.id, next);
      setTasks((current) =>
        sortTasks(current.map((item) => (item.id === task.id ? updated : item))),
      );
      setError(null);
    } catch (e) {
      if (isNotFound(e)) {
        removeFromList(task.id);
      } else {
        setError(messageOf(e));
      }
    }
  };

  const removeTask = async (task: Task) => {
    try {
      await deletePersonalTask(task.id);
      removeFromList(task.id);
      setError(null);
    } catch (e) {
      if (isNotFound(e)) {
        removeFromList(task.id);
      } else {
        setError(messageOf(e));
      }
    }
  };

  const confirmDelete = (task: Task) => {
    Alert.alert('Delete task', `Delete "${task.title}"?`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => void removeTask(task) },
    ]);
  };

  const clearFilters = () => {
    setSearchInput('');
    setSearch('');
    setStatus(null);
  };

  const visible =
    showDone || status === 'done'
      ? tasks
      : tasks.filter((task) => task.status !== 'done');

  const renderEmpty = () => {
    if (!loaded || error) return null;
    if (search.trim().length > 0 || status !== null) {
      return (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>Nothing matches.</Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Clear filters"
            onPress={clearFilters}
            style={styles.button}
          >
            <Text style={styles.buttonText}>Clear filters</Text>
          </Pressable>
        </View>
      );
    }
    if (tasks.length === 0) {
      return (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>No tasks yet. Add one above.</Text>
        </View>
      );
    }
    return (
      <View style={styles.empty}>
        <Text style={styles.emptyText}>
          No open tasks. Turn on Show done to see finished ones.
        </Text>
      </View>
    );
  };

  const renderItem = ({ item }: { item: Task }) => {
    const done = item.status === 'done';
    return (
      <View style={styles.row}>
        <Pressable
          accessibilityRole="checkbox"
          accessibilityState={{ checked: done }}
          accessibilityLabel={item.title}
          onPress={() => void toggleTask(item)}
          style={styles.box}
        >
          <Text style={styles.boxText}>{done ? '☑' : '☐'}</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={`Edit ${item.title}`}
          onPress={() => router.push(`/task/${item.id}`)}
          style={styles.body}
        >
          <Text style={[styles.taskTitle, done && styles.struck]}>{item.title}</Text>
          <Text style={styles.meta}>{`${priorityName(item.priority)} priority`}</Text>
          {item.due_date ? <Text style={styles.meta}>{`Due ${item.due_date}`}</Text> : null}
          {isOverdue(item) ? <Text style={styles.overdue}>Overdue</Text> : null}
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
  };

  return (
    <SafeAreaView style={styles.screen}>
      <View style={styles.header}>
        <Text style={styles.heading}>My tasks</Text>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Sign out"
          onPress={() => void signOut()}
          style={styles.button}
        >
          <Text style={styles.buttonText}>Sign out</Text>
        </Pressable>
      </View>

      <View style={styles.addRow}>
        <TextInput
          style={[styles.input, styles.grow]}
          placeholder="What needs doing?"
          value={title}
          onChangeText={setTitle}
          onSubmitEditing={() => void addTask()}
          returnKeyType="done"
        />
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Add"
          onPress={() => void addTask()}
          style={styles.button}
        >
          <Text style={styles.buttonText}>Add</Text>
        </Pressable>
      </View>

      <TextInput
        style={styles.input}
        placeholder="Search tasks"
        accessibilityLabel="Search tasks"
        value={searchInput}
        onChangeText={setSearchInput}
      />

      <View style={styles.filters}>
        {STATUS_OPTIONS.map((option) => {
          const selected = status === option.value;
          return (
            <Pressable
              key={option.label}
              accessibilityRole="radio"
              accessibilityLabel={option.label}
              accessibilityState={{ selected }}
              onPress={() => setStatus(option.value)}
              style={[styles.chip, selected && styles.chipSelected]}
            >
              <Text style={selected ? styles.chipSelectedText : styles.chipText}>
                {option.label}
              </Text>
            </Pressable>
          );
        })}
      </View>

      <Pressable
        accessibilityRole="checkbox"
        accessibilityLabel="Show done tasks"
        accessibilityState={{ checked: showDone }}
        onPress={() => setShowDone((current) => !current)}
        style={styles.showDone}
      >
        <Text style={styles.boxText}>{showDone ? '☑' : '☐'}</Text>
        <Text style={styles.showDoneText}>Show done</Text>
      </Pressable>

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <FlatList
        testID="task-list"
        data={visible}
        keyExtractor={(item) => String(item.id)}
        renderItem={renderItem}
        refreshing={refreshing}
        onRefresh={() => void onRefresh()}
        ListEmptyComponent={renderEmpty}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, padding: 16, backgroundColor: '#fff' },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  heading: { fontSize: 24, fontWeight: '700' },
  addRow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 8 },
  grow: { flex: 1 },
  input: {
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    marginBottom: 8,
  },
  button: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 8,
    backgroundColor: '#2563eb',
    marginBottom: 8,
  },
  buttonText: { color: '#fff', fontWeight: '600' },
  filters: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 8 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#2563eb',
  },
  chipSelected: { backgroundColor: '#2563eb' },
  chipText: { color: '#2563eb' },
  chipSelectedText: { color: '#fff' },
  showDone: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 8 },
  showDoneText: { fontSize: 16 },
  error: { color: '#c00', marginBottom: 8 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 8,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#ddd',
  },
  box: { padding: 8 },
  boxText: { fontSize: 22 },
  body: { flex: 1, paddingHorizontal: 4 },
  taskTitle: { fontSize: 16 },
  struck: { textDecorationLine: 'line-through', color: '#888' },
  meta: { fontSize: 12, color: '#666' },
  overdue: { fontSize: 12, color: '#c00' },
  delete: { padding: 8 },
  deleteText: { fontSize: 18, color: '#c00' },
  empty: { alignItems: 'center', paddingVertical: 24 },
  emptyText: { fontSize: 16, color: '#555', marginBottom: 8, textAlign: 'center' },
});