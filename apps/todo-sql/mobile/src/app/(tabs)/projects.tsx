import { useCallback, useMemo, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { ScreenHeader } from '../../components/ScreenHeader';
import { ProgressBar } from '../../components/ProgressBar';
import { ApiError } from '../../http';
import {
  listProjectProgress,
  listProjects,
  PROJECT_STATUSES,
  PROJECT_STATUS_NAMES,
  ROLES,
  ROLE_NAMES,
  type Project,
  type ProjectProgress,
  type ProjectStatus,
  type Role,
} from '../../projectsApi';

export default function Projects() {
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [progress, setProgress] = useState<ProjectProgress[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<ProjectStatus | null>(null);
  const [role, setRole] = useState<Role | null>(null);
  const [overdueOnly, setOverdueOnly] = useState(false);

  const load = useCallback(async () => {
    try {
      const loaded = await listProjects();
      setProjects(loaded);
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError || e instanceof Error ? e.message : String(e));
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
      const text = `${p.name} ${p.description ?? ''}`.toLowerCase();
      if (!words.every((w) => text.includes(w))) return false;
      if (status && p.status !== status) return false;
      if (role && p.role !== role) return false;
      if (overdueOnly) {
        const pr = progressById.get(p.id);
        if (!pr || pr.overdue < 1) return false;
      }
      return true;
    });
  }, [projects, search, status, role, overdueOnly, progressById]);

  const filtersApplied = search.trim().length > 0 || status !== null || role !== null || overdueOnly;

  const clearFilters = () => {
    setSearch('');
    setStatus(null);
    setRole(null);
    setOverdueOnly(false);
  };

  const empty = error
    ? undefined
    : filtersApplied && projects.length > 0
      ? (
        <View style={styles.empty}>
          <Text>Nothing matches.</Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Clear filters"
            onPress={clearFilters}
            style={styles.chip}
          >
            <Text>Clear filters</Text>
          </Pressable>
        </View>
      )
      : (
        <View style={styles.empty}>
          <Text>No projects yet. Create one with New project.</Text>
        </View>
      );

  return (
    <SafeAreaView style={styles.container}>
      <ScreenHeader title="Projects" />
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="New project"
        onPress={() => router.push('/project/new')}
        style={styles.newButton}
      >
        <Text style={styles.newButtonText}>New project</Text>
      </Pressable>
      <TextInput
        style={styles.input}
        placeholder="Search projects"
        accessibilityLabel="Search projects"
        value={search}
        onChangeText={setSearch}
        autoCapitalize="none"
        autoCorrect={false}
      />
      <View style={styles.chips}>
        <Pressable
          accessibilityRole="radio"
          accessibilityLabel="Any status"
          accessibilityState={{ selected: status === null }}
          onPress={() => setStatus(null)}
          style={[styles.chip, status === null && styles.chipSelected]}
        >
          <Text>Any status</Text>
        </Pressable>
        {PROJECT_STATUSES.map((s) => (
          <Pressable
            key={s}
            accessibilityRole="radio"
            accessibilityLabel={PROJECT_STATUS_NAMES[s]}
            accessibilityState={{ selected: status === s }}
            onPress={() => setStatus(s)}
            style={[styles.chip, status === s && styles.chipSelected]}
          >
            <Text>{PROJECT_STATUS_NAMES[s]}</Text>
          </Pressable>
        ))}
      </View>
      <View style={styles.chips}>
        <Pressable
          accessibilityRole="radio"
          accessibilityLabel="Any role"
          accessibilityState={{ selected: role === null }}
          onPress={() => setRole(null)}
          style={[styles.chip, role === null && styles.chipSelected]}
        >
          <Text>Any role</Text>
        </Pressable>
        {ROLES.map((r) => (
          <Pressable
            key={r}
            accessibilityRole="radio"
            accessibilityLabel={ROLE_NAMES[r]}
            accessibilityState={{ selected: role === r }}
            onPress={() => setRole(r)}
            style={[styles.chip, role === r && styles.chipSelected]}
          >
            <Text>{ROLE_NAMES[r]}</Text>
          </Pressable>
        ))}
      </View>
      <Pressable
        accessibilityRole="checkbox"
        accessibilityLabel="Overdue only"
        accessibilityState={{ checked: overdueOnly }}
        onPress={() => setOverdueOnly((v) => !v)}
        style={[styles.chip, styles.overdue, overdueOnly && styles.chipSelected]}
      >
        <Text>Overdue only</Text>
      </Pressable>
      {error ? <Text style={styles.error}>{error}</Text> : null}
      <Text style={styles.count}>
        {shown.length === 1 ? '1 project' : `${shown.length} projects`}
      </Text>
      <FlatList
        testID="project-list"
        data={shown}
        keyExtractor={(item) => String(item.id)}
        refreshing={refreshing}
        onRefresh={() => {
          void onRefresh();
        }}
        ListEmptyComponent={empty}
        renderItem={({ item }) => {
          const pr = progressById.get(item.id);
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
              {pr ? (
                <View style={styles.progress}>
                  <ProgressBar
                    percent={pr.percent_done}
                    label={`${item.name}: ${pr.percent_done}% done`}
                  />
                  <Text>{`${pr.done} of ${pr.total} done`}</Text>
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
  container: { flex: 1 },
  newButton: {
    alignSelf: 'flex-start',
    marginHorizontal: 16,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 6,
    backgroundColor: '#0a58ca',
  },
  newButtonText: { color: '#ffffff', fontSize: 16 },
  input: {
    marginHorizontal: 16,
    marginVertical: 8,
    padding: 8,
    borderWidth: 1,
    borderColor: '#cccccc',
    borderRadius: 6,
  },
  chips: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: 12,
  },
  chip: {
    margin: 4,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderWidth: 1,
    borderColor: '#cccccc',
    borderRadius: 14,
  },
  chipSelected: { backgroundColor: '#dbeafe', borderColor: '#2563eb' },
  overdue: { alignSelf: 'flex-start', marginHorizontal: 16 },
  error: { marginHorizontal: 16, color: '#b00020' },
  count: { marginHorizontal: 16, marginVertical: 8 },
  row: {
    marginHorizontal: 16,
    marginVertical: 6,
    padding: 12,
    borderWidth: 1,
    borderColor: '#e5e7eb',
    borderRadius: 8,
  },
  name: { fontSize: 16, fontWeight: '600' },
  progress: { marginTop: 6 },
  empty: { padding: 16, alignItems: 'center' },
});