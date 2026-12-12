import { useCallback, useMemo, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { ScreenHeader } from '../../components/ScreenHeader';
import { SearchBox } from '../../components/SearchBox';
import { Dropdown } from '../../components/Dropdown';
import { ProgressBar } from '../../components/ProgressBar';
import { ApiError } from '../../http';
import {
  listProjects,
  listProjectProgress,
  PROJECT_STATUSES,
  PROJECT_STATUS_NAMES,
  ROLES,
  ROLE_NAMES,
  type Project,
  type ProjectProgress,
} from '../../projectsApi';

const STATUS_OPTIONS = [
  { value: '', label: 'Any' },
  ...PROJECT_STATUSES.map((status) => ({ value: status, label: PROJECT_STATUS_NAMES[status] })),
];

const ROLE_OPTIONS = [
  { value: '', label: 'Any' },
  ...ROLES.map((role) => ({ value: role, label: ROLE_NAMES[role] })),
];

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return error instanceof Error ? error.message : String(error);
}

export default function Projects(): React.JSX.Element {
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [progress, setProgress] = useState<ProjectProgress[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [role, setRole] = useState('');
  const [overdueOnly, setOverdueOnly] = useState(false);

  const load = useCallback(async () => {
    try {
      const list = await listProjects();
      setProjects(list);
      setError(null);
    } catch (e) {
      setError(errorMessage(e));
      return;
    }
    try {
      setProgress(await listProjectProgress());
    } catch {
      setProgress([]);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }, [load]);

  const progressById = useMemo(() => {
    const map = new Map<number, ProjectProgress>();
    progress.forEach((item) => map.set(item.project_id, item));
    return map;
  }, [progress]);

  const shown = useMemo(() => {
    const words = search.toLowerCase().split(/\s+/).filter((word) => word.length > 0);
    return projects.filter((project) => {
      const text = `${project.name} ${project.description}`.toLowerCase();
      if (!words.every((word) => text.includes(word))) return false;
      if (status !== '' && project.status !== status) return false;
      if (role !== '' && project.role !== role) return false;
      if (overdueOnly) {
        const item = progressById.get(project.id);
        if (!item || item.overdue < 1) return false;
      }
      return true;
    });
  }, [projects, search, status, role, overdueOnly, progressById]);

  const filtersApplied = search.trim() !== '' || status !== '' || role !== '' || overdueOnly;

  const clearFilters = () => {
    setSearch('');
    setStatus('');
    setRole('');
    setOverdueOnly(false);
  };

  const countText = shown.length === 1 ? '1 project' : `${shown.length} projects`;

  const renderEmpty = () => {
    if (error !== null) return null;
    if (filtersApplied && projects.length > 0) {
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
        <Text style={styles.emptyText}>No projects yet. Tap + to create one.</Text>
      </View>
    );
  };

  const renderItem = ({ item }: { item: Project }) => {
    const item_progress = progressById.get(item.id);
    return (
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`Open ${item.name}`}
        onPress={() => router.push(`/project/${item.id}` as never)}
        style={styles.row}
      >
        <Text style={styles.name}>{item.name}</Text>
        <Text style={styles.meta}>{`${item.open_task_count} open of ${item.task_count} tasks`}</Text>
        {item.due_date ? <Text style={styles.meta}>{`Due ${item.due_date}`}</Text> : null}
        <Text style={styles.meta}>{PROJECT_STATUS_NAMES[item.status]}</Text>
        <Text style={styles.meta}>{ROLE_NAMES[item.role]}</Text>
        {item_progress ? (
          <View style={styles.progress}>
            <ProgressBar
              percent={item_progress.percent_done}
              label={`${item.name}: ${item_progress.percent_done}% done`}
            />
            <Text style={styles.meta}>{`${item_progress.done} of ${item_progress.total} done`}</Text>
          </View>
        ) : null}
      </Pressable>
    );
  };

  return (
    <SafeAreaView style={styles.container}>
      <ScreenHeader
        title="Projects"
        addLabel="New project"
        onAdd={() => router.push('/project/new' as never)}
      />
      <View style={styles.filters}>
        <SearchBox value={search} onChangeText={setSearch} placeholder="Search projects" />
        <View style={styles.filterRow}>
          <Dropdown label="Status" options={STATUS_OPTIONS} value={status} onChange={setStatus} />
          <Dropdown label="Role" options={ROLE_OPTIONS} value={role} onChange={setRole} />
          <Pressable
            accessibilityRole="checkbox"
            accessibilityLabel="Overdue only"
            accessibilityState={{ checked: overdueOnly }}
            onPress={() => setOverdueOnly((value) => !value)}
            style={[styles.checkbox, overdueOnly && styles.checkboxOn]}
          >
            <Text style={styles.checkboxText}>Overdue only</Text>
          </Pressable>
        </View>
      </View>
      {error !== null ? <Text style={styles.error}>{error}</Text> : null}
      <Text style={styles.count}>{countText}</Text>
      <FlatList
        testID="project-list"
        data={shown}
        keyExtractor={(item) => String(item.id)}
        renderItem={renderItem}
        refreshing={refreshing}
        onRefresh={() => {
          void onRefresh();
        }}
        ListEmptyComponent={renderEmpty}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#ffffff' },
  filters: { paddingHorizontal: 16, gap: 6 },
  filterRow: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 8 },
  checkbox: {
    borderWidth: 1,
    borderColor: '#d0d0d0',
    borderRadius: 8,
    paddingVertical: 6,
    paddingHorizontal: 10,
    backgroundColor: '#ffffff',
  },
  checkboxOn: { backgroundColor: '#e8f0fe', borderColor: '#2563eb' },
  checkboxText: { fontSize: 14, color: '#222222' },
  error: { color: '#b91c1c', paddingHorizontal: 16, paddingVertical: 6 },
  count: { paddingHorizontal: 16, paddingVertical: 6, fontSize: 13, color: '#6b7280' },
  row: {
    marginHorizontal: 16,
    marginBottom: 10,
    padding: 12,
    borderWidth: 1,
    borderColor: '#e5e7eb',
    borderRadius: 10,
    gap: 2,
  },
  name: { fontSize: 16, fontWeight: '600', color: '#111111' },
  meta: { fontSize: 13, color: '#4b5563' },
  progress: { marginTop: 6, gap: 4 },
  empty: { alignItems: 'center', padding: 24, gap: 12 },
  emptyText: { fontSize: 15, color: '#4b5563' },
  clearButton: {
    paddingVertical: 8,
    paddingHorizontal: 14,
    borderRadius: 8,
    backgroundColor: '#2563eb',
  },
  clearText: { color: '#ffffff', fontWeight: '600' },
});