import { useCallback, useMemo, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { ScreenHeader } from '../../components/ScreenHeader';
import { SearchBox } from '../../components/SearchBox';
import { ProgressBar } from '../../components/ProgressBar';
import { ApiError } from '../../http';
import {
  listProjects,
  listProjectProgress,
  PROJECT_STATUSES,
  PROJECT_STATUS_NAMES,
  ROLES,
  ROLE_NAMES,
} from '../../projectsApi';
import type { Project, ProjectProgress, ProjectStatus, Role } from '../../projectsApi';

type StatusFilter = ProjectStatus | null;
type RoleFilter = Role | null;

export default function Projects() {
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [progress, setProgress] = useState<ProjectProgress[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<StatusFilter>(null);
  const [role, setRole] = useState<RoleFilter>(null);
  const [overdueOnly, setOverdueOnly] = useState(false);

  const load = useCallback(async () => {
    try {
      const list = await listProjects();
      setProjects(list);
      setError(null);
    } catch (e) {
      setError(
        e instanceof ApiError || e instanceof Error ? e.message : String(e),
      );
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
    progress.forEach((p) => map.set(p.project_id, p));
    return map;
  }, [progress]);

  const shown = useMemo(() => {
    const words = search.toLowerCase().split(/\s+/).filter((w) => w.length > 0);
    return projects.filter((p) => {
      const text = `${p.name} ${p.description}`.toLowerCase();
      if (!words.every((w) => text.includes(w))) return false;
      if (status !== null && p.status !== status) return false;
      if (role !== null && p.role !== role) return false;
      if (overdueOnly) {
        const info = progressById.get(p.id);
        if (!info || info.overdue < 1) return false;
      }
      return true;
    });
  }, [projects, search, status, role, overdueOnly, progressById]);

  const filtersApplied =
    search.trim().length > 0 || status !== null || role !== null || overdueOnly;

  const clearFilters = () => {
    setSearch('');
    setStatus(null);
    setRole(null);
    setOverdueOnly(false);
  };

  const count = shown.length === 1 ? '1 project' : `${shown.length} projects`;

  const renderEmpty = () => {
    if (error !== null) return null;
    if (filtersApplied && projects.length > 0) {
      return (
        <View style={styles.empty}>
          <Text>Nothing matches.</Text>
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
        <Text>No projects yet. Tap + to create one.</Text>
      </View>
    );
  };

  const chip = (label: string, selected: boolean, onPress: () => void) => (
    <Pressable
      key={label}
      accessibilityRole="radio"
      accessibilityLabel={label}
      accessibilityState={{ selected }}
      onPress={onPress}
      style={[styles.chip, selected && styles.chipSelected]}
    >
      <Text style={selected ? styles.chipTextSelected : styles.chipText}>{label}</Text>
    </Pressable>
  );

  return (
    <SafeAreaView style={styles.container}>
      <ScreenHeader
        title="Projects"
        addLabel="New project"
        onAdd={() => router.push('/project/new')}
      />
      <View style={styles.filters}>
        <SearchBox value={search} onChangeText={setSearch} placeholder="Search projects" />
        <View style={styles.chipRow}>
          {chip('Any status', status === null, () => setStatus(null))}
          {PROJECT_STATUSES.map((s) =>
            chip(PROJECT_STATUS_NAMES[s], status === s, () => setStatus(s)),
          )}
        </View>
        <View style={styles.chipRow}>
          {chip('Any role', role === null, () => setRole(null))}
          {ROLES.map((r) => chip(ROLE_NAMES[r], role === r, () => setRole(r)))}
        </View>
        <Pressable
          accessibilityRole="checkbox"
          accessibilityLabel="Overdue only"
          accessibilityState={{ checked: overdueOnly }}
          onPress={() => setOverdueOnly((v) => !v)}
          style={[styles.chip, overdueOnly && styles.chipSelected, styles.overdue]}
        >
          <Text style={overdueOnly ? styles.chipTextSelected : styles.chipText}>
            Overdue only
          </Text>
        </Pressable>
        <Text style={styles.count}>{count}</Text>
        {error !== null ? <Text style={styles.error}>{error}</Text> : null}
      </View>
      <FlatList
        testID="project-list"
        data={shown}
        keyExtractor={(p) => String(p.id)}
        refreshing={refreshing}
        onRefresh={() => {
          void onRefresh();
        }}
        ListEmptyComponent={renderEmpty}
        renderItem={({ item }) => {
          const info = progressById.get(item.id);
          return (
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={`Open ${item.name}`}
              onPress={() => router.push(`/project/${item.id}`)}
              style={styles.row}
            >
              <Text style={styles.name}>{item.name}</Text>
              <Text>{`${item.open_task_count} open of ${item.task_count} tasks`}</Text>
              {item.due_date ? <Text>{`Due ${item.due_date}`}</Text> : null}
              <Text>{PROJECT_STATUS_NAMES[item.status]}</Text>
              <Text>{ROLE_NAMES[item.role]}</Text>
              {info ? (
                <View style={styles.progress}>
                  <ProgressBar
                    percent={info.percent_done}
                    label={`${item.name}: ${info.percent_done}% done`}
                  />
                  <Text>{`${info.done} of ${info.total} done`}</Text>
                </View>
              ) : null}
            </Pressable>
          );
        }}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#ffffff' },
  filters: { paddingHorizontal: 16, gap: 8 },
  chipRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  chip: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: '#d9d9d9',
  },
  chipSelected: { backgroundColor: '#2563eb', borderColor: '#2563eb' },
  chipText: { color: '#111827' },
  chipTextSelected: { color: '#ffffff' },
  overdue: { alignSelf: 'flex-start' },
  count: { color: '#6b7280' },
  error: { color: '#b91c1c' },
  row: {
    marginHorizontal: 16,
    marginVertical: 6,
    padding: 12,
    borderWidth: 1,
    borderColor: '#e5e7eb',
    borderRadius: 10,
    gap: 4,
  },
  name: { fontSize: 16, fontWeight: '600' },
  progress: { gap: 4, marginTop: 4 },
  empty: { alignItems: 'center', padding: 24, gap: 12 },
  clear: {
    paddingHorizontal: 14,
    paddingVertical: 6,
    borderRadius: 8,
    backgroundColor: '#2563eb',
  },
  clearText: { color: '#ffffff', fontWeight: '600' },
});