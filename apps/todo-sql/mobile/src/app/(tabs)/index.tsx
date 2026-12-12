import { useCallback, useEffect, useRef, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { ScreenHeader } from '../../components/ScreenHeader';
import { SearchBox } from '../../components/SearchBox';
import { TaskFilters } from '../../components/TaskFilters';
import { TaskRow } from '../../components/TaskRow';
import type { RowTask } from '../../components/TaskRow';
import { ApiError } from '../../http';
import { STATUS_NAMES } from '../../labels';
import {
  createPersonalTask,
  deletePersonalTask,
  listPersonalTasks,
  setTaskStatus,
  sortTasks,
} from '../../tasksApi';
import type { Task, TaskStatus } from '../../tasksApi';

const SEARCH_DELAY_MS = 300;

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && error.status === 404;
}

export default function Tasks(): React.JSX.Element {
  const router = useRouter();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState('');
  const [search, setSearch] = useState('');
  const [appliedSearch, setAppliedSearch] = useState('');
  const [status, setStatus] = useState<TaskStatus | undefined>(undefined);
  const [showDone, setShowDone] = useState(false);
  const latestRequest = useRef(0);

  useEffect(() => {
    const timer = setTimeout(() => setAppliedSearch(search), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [search]);

  const load = useCallback(async () => {
    latestRequest.current += 1;
    const requestId = latestRequest.current;
    try {
      const result = await listPersonalTasks({ q: appliedSearch, status });
      if (requestId !== latestRequest.current) return;
      setTasks(result);
      setError(null);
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

  const refresh = async () => {
    setRefreshing(true);
    try {
      await load();
    } finally {
      setRefreshing(false);
    }
  };

  const submit = async () => {
    const trimmed = title.trim();
    if (trimmed.length === 0) return;
    try {
      const created = await createPersonalTask(trimmed);
      setTasks((current) => sortTasks([...current, created]));
      setTitle('');
      setAdding(false);
      setError(null);
    } catch (failure) {
      setError(messageOf(failure));
    }
  };

  const removeLocally = (id: number) => {
    setTasks((current) => current.filter((task) => task.id !== id));
  };

  const toggle = async (task: RowTask) => {
    const next: TaskStatus = task.status === 'done' ? 'backlog' : 'done';
    try {
      const updated = await setTaskStatus(task.id, next);
      setTasks((current) =>
        sortTasks(current.map((item) => (item.id === updated.id ? updated : item))),
      );
      setError(null);
    } catch (failure) {
      if (isNotFound(failure)) {
        removeLocally(task.id);
        return;
      }
      setError(messageOf(failure));
    }
  };

  const remove = async (task: RowTask) => {
    try {
      await deletePersonalTask(task.id);
      removeLocally(task.id);
      setError(null);
    } catch (failure) {
      if (isNotFound(failure)) {
        removeLocally(task.id);
        return;
      }
      setError(messageOf(failure));
    }
  };

  const clearFilters = () => {
    setSearch('');
    setAppliedSearch('');
    setStatus(undefined);
  };

  const visible = tasks.filter(
    (task) => showDone || status === 'done' || task.status !== 'done',
  );
  const filtered = appliedSearch.trim().length > 0 || status !== undefined;

  const renderEmpty = () => {
    if (error !== null) return null;
    if (filtered) {
      return (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>Nothing matches.</Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Clear filters"
            onPress={clearFilters}
            style={styles.clearButton}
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
            ? 'No tasks yet. Tap + to add one.'
            : `No open tasks. Turn on Show ${STATUS_NAMES.done.toLowerCase()} to see finished ones.`}
        </Text>
      </View>
    );
  };

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <ScreenHeader
        title="My tasks"
        addLabel="Add task"
        onAdd={() => setAdding((current) => !current)}
      />
      {adding ? (
        <View style={styles.addRow}>
          <TextInput
            style={styles.addInput}
            placeholder="What needs doing?"
            value={title}
            onChangeText={setTitle}
            onSubmitEditing={() => {
              void submit();
            }}
            returnKeyType="done"
          />
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Add"
            onPress={() => {
              void submit();
            }}
            style={styles.addButton}
          >
            <Text style={styles.addButtonText}>Add</Text>
          </Pressable>
        </View>
      ) : null}
      <View style={styles.search}>
        <SearchBox value={search} onChangeText={setSearch} placeholder="Search tasks" />
      </View>
      <TaskFilters
        status={status}
        onStatusChange={setStatus}
        showDone={showDone}
        onShowDoneChange={setShowDone}
      />
      {error !== null ? <Text style={styles.error}>{error}</Text> : null}
      <FlatList
        testID="task-list"
        data={visible}
        keyExtractor={(task) => String(task.id)}
        renderItem={({ item }) => (
          <TaskRow
            task={item}
            onToggle={(task) => {
              void toggle(task);
            }}
            onOpen={(task) => router.push(`/task/${task.id}`)}
            onDelete={(task) => {
              void remove(task);
            }}
          />
        )}
        refreshing={refreshing}
        onRefresh={() => {
          void refresh();
        }}
        ListEmptyComponent={renderEmpty}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  addRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 8,
    gap: 8,
  },
  addInput: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#d9d9d9',
    borderRadius: 10,
    paddingHorizontal: 10,
    paddingVertical: 8,
    fontSize: 16,
  },
  addButton: {
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 10,
    backgroundColor: '#2563eb',
  },
  addButtonText: {
    color: '#ffffff',
    fontWeight: '600',
  },
  search: {
    paddingHorizontal: 16,
    paddingVertical: 4,
  },
  error: {
    color: '#b91c1c',
    paddingHorizontal: 16,
    paddingVertical: 6,
  },
  empty: {
    alignItems: 'center',
    padding: 24,
    gap: 12,
  },
  emptyText: {
    fontSize: 15,
    color: '#6b7280',
    textAlign: 'center',
  },
  clearButton: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: '#2563eb',
  },
  clearText: {
    color: '#2563eb',
    fontWeight: '600',
  },
});