import { useCallback, useEffect, useRef, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { ScreenHeader } from '../../components/ScreenHeader';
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
  const [loaded, setLoaded] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [newTitle, setNewTitle] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [appliedSearch, setAppliedSearch] = useState('');
  const [status, setStatus] = useState<TaskStatus | undefined>(undefined);
  const [showDone, setShowDone] = useState(false);
  const latestRequest = useRef(0);

  useEffect(() => {
    const timer = setTimeout(() => setAppliedSearch(searchInput), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const load = useCallback(
    async (manual: boolean) => {
      const requestId = ++latestRequest.current;
      if (manual) {
        setRefreshing(true);
      }
      try {
        const result = await listPersonalTasks({ q: appliedSearch, status });
        if (requestId !== latestRequest.current) return;
        setTasks(result);
        setError(null);
        setLoaded(true);
      } catch (failure) {
        if (requestId !== latestRequest.current) return;
        setError(messageOf(failure));
      } finally {
        if (manual && requestId === latestRequest.current) {
          setRefreshing(false);
        }
      }
    },
    [appliedSearch, status],
  );

  useFocusEffect(
    useCallback(() => {
      void load(false);
    }, [load]),
  );

  const removeFromList = (id: number) => {
    setTasks((current) => current.filter((task) => task.id !== id));
  };

  const handleAdd = async () => {
    const trimmed = newTitle.trim();
    if (trimmed.length === 0) return;
    try {
      const created = await createPersonalTask(trimmed);
      setTasks((current) => sortTasks([...current, created]));
      setNewTitle('');
      setError(null);
    } catch (failure) {
      setError(messageOf(failure));
    }
  };

  const handleToggle = async (row: RowTask) => {
    const next: TaskStatus = row.status === 'done' ? 'backlog' : 'done';
    try {
      const updated = await setTaskStatus(row.id, next);
      setTasks((current) =>
        sortTasks(current.map((task) => (task.id === updated.id ? updated : task))),
      );
      setError(null);
    } catch (failure) {
      if (isNotFound(failure)) {
        removeFromList(row.id);
      } else {
        setError(messageOf(failure));
      }
    }
  };

  const handleDelete = async (row: RowTask) => {
    try {
      await deletePersonalTask(row.id);
      removeFromList(row.id);
      setError(null);
    } catch (failure) {
      if (isNotFound(failure)) {
        removeFromList(row.id);
      } else {
        setError(messageOf(failure));
      }
    }
  };

  const clearFilters = () => {
    setSearchInput('');
    setAppliedSearch('');
    setStatus(undefined);
  };

  const visibleTasks =
    showDone || status === 'done' ? tasks : tasks.filter((task) => task.status !== 'done');
  const filtering = appliedSearch.trim().length > 0 || status !== undefined;

  const renderEmpty = () => {
    if (!loaded || error !== null) return null;
    if (filtering) {
      return (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>Nothing matches.</Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Clear filters"
            onPress={clearFilters}
            style={styles.clearButton}
          >
            <Text style={styles.clearButtonText}>Clear filters</Text>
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
          {`No open tasks. Turn on Show ${STATUS_NAMES.done.toLowerCase()} to see finished ones.`}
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
          value={newTitle}
          onChangeText={setNewTitle}
          onSubmitEditing={() => {
            void handleAdd();
          }}
          returnKeyType="done"
        />
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Add"
          onPress={() => {
            void handleAdd();
          }}
          style={styles.addButton}
        >
          <Text style={styles.addButtonText}>Add</Text>
        </Pressable>
      </View>
      <View style={styles.searchRow}>
        <TextInput
          style={styles.input}
          placeholder="Search tasks"
          accessibilityLabel="Search tasks"
          value={searchInput}
          onChangeText={setSearchInput}
          autoCapitalize="none"
          autoCorrect={false}
        />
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
        data={visibleTasks}
        keyExtractor={(task) => String(task.id)}
        renderItem={({ item }) => (
          <TaskRow
            task={item}
            onToggle={(row) => {
              void handleToggle(row);
            }}
            onOpen={(row) => router.push(`/task/${row.id}`)}
            onDelete={(row) => {
              void handleDelete(row);
            }}
          />
        )}
        refreshing={refreshing}
        onRefresh={() => {
          void load(true);
        }}
        ListEmptyComponent={renderEmpty}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  addRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingHorizontal: 16,
    paddingBottom: 8,
  },
  searchRow: {
    paddingHorizontal: 16,
    paddingBottom: 4,
  },
  input: {
    borderWidth: 1,
    borderColor: '#9ca3af',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 16,
  },
  addInput: {
    flex: 1,
  },
  addButton: {
    backgroundColor: '#2563eb',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  addButtonText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
  },
  error: {
    color: '#b91c1c',
    paddingHorizontal: 16,
    paddingVertical: 8,
    fontSize: 14,
  },
  empty: {
    alignItems: 'center',
    padding: 24,
    gap: 12,
  },
  emptyText: {
    fontSize: 16,
    color: '#555555',
    textAlign: 'center',
  },
  clearButton: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#2563eb',
  },
  clearButtonText: {
    color: '#2563eb',
    fontSize: 16,
  },
});