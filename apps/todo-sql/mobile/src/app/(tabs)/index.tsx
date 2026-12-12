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
import { ScreenHeader } from '../../components/ScreenHeader';
import { ApiError } from '../../http';
import {
  createPersonalTask,
  deletePersonalTask,
  listPersonalTasks,
  setTaskStatus,
  sortTasks,
  type Task,
  type TaskStatus,
} from '../../tasksApi';
import { STATUS_NAMES, isOverdue, priorityName } from '../../labels';

const SEARCH_DELAY_MS = 300;

const STATUS_OPTIONS: { label: string; value: TaskStatus | undefined }[] = [
  { label: 'All', value: undefined },
  { label: STATUS_NAMES.backlog, value: 'backlog' },
  { label: STATUS_NAMES.in_progress, value: 'in_progress' },
  { label: STATUS_NAMES.done, value: 'done' },
];

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && error.status === 404;
}

type TaskRowProps = {
  task: Task;
  onToggle: (task: Task) => void;
  onEdit: (task: Task) => void;
  onDelete: (task: Task) => void;
};

function TaskRow({ task, onToggle, onEdit, onDelete }: TaskRowProps) {
  const done = task.status === 'done';
  const overdue = isOverdue(task);

  return (
    <View style={styles.row}>
      <Pressable
        accessibilityRole="checkbox"
        accessibilityState={{ checked: done }}
        accessibilityLabel={task.title}
        onPress={() => onToggle(task)}
        style={styles.box}
      >
        <Text style={styles.boxText}>{done ? '☑' : '☐'}</Text>
      </Pressable>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`Edit ${task.title}`}
        onPress={() => onEdit(task)}
        style={styles.body}
      >
        <Text style={[styles.rowTitle, done && styles.rowTitleDone]}>{task.title}</Text>
        <Text style={styles.meta}>{`${priorityName(task.priority)} priority`}</Text>
        {task.due_date ? <Text style={styles.meta}>{`Due ${task.due_date}`}</Text> : null}
        {overdue ? <Text style={styles.overdue}>Overdue</Text> : null}
      </Pressable>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`Delete ${task.title}`}
        onPress={() => onDelete(task)}
        style={styles.delete}
      >
        <Text style={styles.deleteText}>✕</Text>
      </Pressable>
    </View>
  );
}

export default function Tasks() {
  const router = useRouter();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [title, setTitle] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [appliedSearch, setAppliedSearch] = useState('');
  const [status, setStatus] = useState<TaskStatus | undefined>(undefined);
  const [showDone, setShowDone] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const latestRequest = useRef(0);

  useEffect(() => {
    const timer = setTimeout(() => setAppliedSearch(searchInput), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const load = useCallback(async () => {
    latestRequest.current += 1;
    const requestId = latestRequest.current;
    try {
      const result = await listPersonalTasks({ q: appliedSearch, status });
      if (requestId !== latestRequest.current) return;
      setTasks(result);
      setError(null);
      setLoaded(true);
    } catch (failure) {
      if (requestId !== latestRequest.current) return;
      setError(messageOf(failure));
    }
  }, [appliedSearch, status]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const refresh = useCallback(async () => {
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
    } catch (failure) {
      setError(messageOf(failure));
    }
  };

  const toggleTask = async (task: Task) => {
    const next: TaskStatus = task.status === 'done' ? 'backlog' : 'done';
    try {
      const updated = await setTaskStatus(task.id, next);
      setTasks((current) =>
        sortTasks(current.map((item) => (item.id === task.id ? updated : item))),
      );
      setError(null);
    } catch (failure) {
      if (isNotFound(failure)) {
        setTasks((current) => current.filter((item) => item.id !== task.id));
        return;
      }
      setError(messageOf(failure));
    }
  };

  const removeTask = async (task: Task) => {
    try {
      await deletePersonalTask(task.id);
      setTasks((current) => current.filter((item) => item.id !== task.id));
      setError(null);
    } catch (failure) {
      if (isNotFound(failure)) {
        setTasks((current) => current.filter((item) => item.id !== task.id));
        return;
      }
      setError(messageOf(failure));
    }
  };

  const confirmDelete = (task: Task) => {
    Alert.alert('Delete task', `Delete "${task.title}"?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: () => {
          void removeTask(task);
        },
      },
    ]);
  };

  const clearFilters = () => {
    setSearchInput('');
    setAppliedSearch('');
    setStatus(undefined);
  };

  const includeDone = showDone || status === 'done';
  const visible = includeDone ? tasks : tasks.filter((task) => task.status !== 'done');
  const filtered = appliedSearch.trim().length > 0 || status !== undefined;

  const renderEmpty = () => {
    if (!loaded || error !== null) return null;
    if (filtered) {
      return (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>Nothing matches.</Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Clear filters"
            onPress={clearFilters}
            style={styles.clear}
          >
            <Text style={styles.clearText}>Clear filters</Text>
          </Pressable>
        </View>
      );
    }
    return (
      <View style={styles.empty}>
        <Text style={styles.emptyText}>
          {tasks.length === 0
            ? 'No tasks yet. Add one above.'
            : 'No open tasks. Turn on Show done to see finished ones.'}
        </Text>
      </View>
    );
  };

  return (
    <SafeAreaView style={styles.screen}>
      <ScreenHeader title="My tasks" />
      <View style={styles.addRow}>
        <TextInput
          style={[styles.input, styles.addInput]}
          placeholder="What needs doing?"
          value={title}
          onChangeText={setTitle}
          onSubmitEditing={() => {
            void addTask();
          }}
          returnKeyType="done"
        />
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Add"
          onPress={() => {
            void addTask();
          }}
          style={styles.addButton}
        >
          <Text style={styles.addButtonText}>Add</Text>
        </Pressable>
      </View>
      <TextInput
        style={[styles.input, styles.search]}
        placeholder="Search tasks"
        accessibilityLabel="Search tasks"
        value={searchInput}
        onChangeText={setSearchInput}
        autoCapitalize="none"
        autoCorrect={false}
      />
      <View style={styles.filters}>
        {STATUS_OPTIONS.map((option) => {
          const selected = option.value === status;
          return (
            <Pressable
              key={option.label}
              accessibilityRole="radio"
              accessibilityLabel={option.label}
              accessibilityState={{ selected }}
              onPress={() => setStatus(option.value)}
              style={[styles.chip, selected && styles.chipSelected]}
            >
              <Text style={[styles.chipText, selected && styles.chipTextSelected]}>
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
      {error !== null ? <Text style={styles.error}>{error}</Text> : null}
      <FlatList
        testID="task-list"
        data={visible}
        keyExtractor={(task) => String(task.id)}
        renderItem={({ item }) => (
          <TaskRow
            task={item}
            onToggle={(task) => {
              void toggleTask(task);
            }}
            onEdit={(task) => router.push(`/task/${task.id}`)}
            onDelete={confirmDelete}
          />
        )}
        refreshing={refreshing}
        onRefresh={() => {
          void refresh();
        }}
        ListEmptyComponent={renderEmpty}
        contentContainerStyle={styles.listContent}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#fff' },
  addRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    gap: 8,
  },
  input: {
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 16,
  },
  addInput: { flex: 1 },
  addButton: {
    backgroundColor: '#0a58ca',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  addButtonText: { color: '#fff', fontSize: 16, fontWeight: '600' },
  search: { marginHorizontal: 16, marginTop: 12 },
  filters: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: 16,
    paddingTop: 12,
    gap: 8,
  },
  chip: {
    borderWidth: 1,
    borderColor: '#0a58ca',
    borderRadius: 16,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  chipSelected: { backgroundColor: '#0a58ca' },
  chipText: { color: '#0a58ca', fontSize: 14 },
  chipTextSelected: { color: '#fff' },
  showDone: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 10,
    gap: 8,
  },
  showDoneText: { fontSize: 16 },
  error: { color: '#c00', paddingHorizontal: 16, paddingBottom: 8 },
  listContent: { paddingBottom: 24 },
  row: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    paddingHorizontal: 16,
    paddingVertical: 8,
    gap: 8,
  },
  box: { paddingVertical: 2 },
  boxText: { fontSize: 22 },
  body: { flex: 1 },
  rowTitle: { fontSize: 16 },
  rowTitleDone: { textDecorationLine: 'line-through', color: '#777' },
  meta: { fontSize: 13, color: '#555' },
  overdue: { fontSize: 13, color: '#c00' },
  delete: { paddingHorizontal: 8, paddingVertical: 4 },
  deleteText: { fontSize: 18, color: '#c00' },
  empty: { alignItems: 'center', padding: 24, gap: 12 },
  emptyText: { fontSize: 16, color: '#555', textAlign: 'center' },
  clear: { paddingHorizontal: 12, paddingVertical: 8 },
  clearText: { fontSize: 16, color: '#0a58ca' },
});