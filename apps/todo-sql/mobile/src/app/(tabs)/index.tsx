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

export default function Tasks() {
  const router = useRouter();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [searchText, setSearchText] = useState('');
  const [appliedSearch, setAppliedSearch] = useState('');
  const [status, setStatus] = useState<TaskStatus | undefined>(undefined);
  const [showDone, setShowDone] = useState(false);
  const [addVisible, setAddVisible] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const latestRequest = useRef(0);

  useEffect(() => {
    const timer = setTimeout(() => setAppliedSearch(searchText), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [searchText]);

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

  const onRefresh = async () => {
    setRefreshing(true);
    try {
      await load();
    } finally {
      setRefreshing(false);
    }
  };

  const removeFromList = (id: number) => {
    setTasks((current) => current.filter((task) => task.id !== id));
  };

  const addTask = async () => {
    const title = newTitle.trim();
    if (title.length === 0) return;
    try {
      const created = await createPersonalTask(title);
      setTasks((current) => sortTasks([...current, created]));
      setError(null);
      setNewTitle('');
      setAddVisible(false);
    } catch (failure) {
      setError(messageOf(failure));
    }
  };

  const toggleTask = async (task: RowTask) => {
    const next: TaskStatus = task.status === 'done' ? 'backlog' : 'done';
    try {
      const updated = await setTaskStatus(task.id, next);
      setTasks((current) =>
        sortTasks(current.map((item) => (item.id === updated.id ? updated : item))),
      );
      setError(null);
    } catch (failure) {
      if (isNotFound(failure)) {
        removeFromList(task.id);
      } else {
        setError(messageOf(failure));
      }
    }
  };

  const deleteTask = async (task: RowTask) => {
    try {
      await deletePersonalTask(task.id);
      removeFromList(task.id);
      setError(null);
    } catch (failure) {
      if (isNotFound(failure)) {
        removeFromList(task.id);
      } else {
        setError(messageOf(failure));
      }
    }
  };

  const clearFilters = () => {
    setSearchText('');
    setAppliedSearch('');
    setStatus(undefined);
  };

  const visibleTasks =
    showDone || status === 'done' ? tasks : tasks.filter((task) => task.status !== 'done');
  const filtersApplied = appliedSearch.trim().length > 0 || status !== undefined;

  let emptyContent: React.JSX.Element | undefined;
  if (loaded && error === null) {
    if (filtersApplied) {
      emptyContent = (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>Nothing matches.</Text>
          {status !== undefined ? (
            <Text style={styles.emptyText}>Status: {STATUS_NAMES[status]}</Text>
          ) : null}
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
    } else if (tasks.length === 0) {
      emptyContent = (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>No tasks yet. Tap + to add one.</Text>
        </View>
      );
    } else {
      emptyContent = (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>
            No open tasks. Turn on Show done to see finished ones.
          </Text>
        </View>
      );
    }
  }

  return (
    <SafeAreaView style={styles.screen}>
      <ScreenHeader
        title="My tasks"
        addLabel="Add task"
        onAdd={() => setAddVisible((visible) => !visible)}
      />
      {addVisible ? (
        <View style={styles.addRow}>
          <TextInput
            style={styles.addInput}
            value={newTitle}
            onChangeText={setNewTitle}
            placeholder="What needs doing?"
            returnKeyType="done"
            onSubmitEditing={() => {
              void addTask();
            }}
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
      ) : null}
      <View style={styles.search}>
        <SearchBox value={searchText} onChangeText={setSearchText} placeholder="Search tasks" />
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
        refreshing={refreshing}
        onRefresh={() => {
          void onRefresh();
        }}
        renderItem={({ item }) => (
          <TaskRow
            task={item}
            onToggle={(task) => {
              void toggleTask(task);
            }}
            onOpen={(task) => router.push(`/task/${task.id}`)}
            onDelete={(task) => {
              void deleteTask(task);
            }}
          />
        )}
        ListEmptyComponent={emptyContent}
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
    paddingVertical: 8,
  },
  addInput: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#d9d9d9',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 16,
  },
  addButton: {
    backgroundColor: '#2563eb',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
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
    paddingVertical: 8,
  },
  empty: {
    alignItems: 'center',
    padding: 24,
    gap: 12,
  },
  emptyText: {
    fontSize: 15,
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
  clearText: {
    color: '#2563eb',
    fontWeight: '600',
  },
});