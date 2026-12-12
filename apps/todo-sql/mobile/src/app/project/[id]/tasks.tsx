import { useCallback, useRef, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useLocalSearchParams, useRouter } from 'expo-router';
import { ActionButton } from '../../../components/ActionButton';
import { TaskFilters } from '../../../components/TaskFilters';
import { TaskRow } from '../../../components/TaskRow';
import type { RowTask } from '../../../components/TaskRow';
import { ApiError } from '../../../http';
import { priorityName } from '../../../labels';
import { getProject } from '../../../projectsApi';
import type { Project } from '../../../projectsApi';
import {
  deleteProjectTask,
  listProjectTasks,
  updateProjectTask,
} from '../../../projectTasksApi';
import type { ProjectTask } from '../../../projectTasksApi';
import { listMilestones } from '../../../teamApi';
import type { TaskStatus } from '../../../tasksApi';

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export default function ProjectTasks() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id;
  const projectId = Number(rawId);

  const [project, setProject] = useState<Project | null>(null);
  const [milestoneNames, setMilestoneNames] = useState<Record<number, string>>({});
  const [tasks, setTasks] = useState<ProjectTask[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [mine, setMine] = useState(false);
  const [status, setStatus] = useState<TaskStatus | undefined>(undefined);
  const [showDone, setShowDone] = useState(false);
  const latestLoad = useRef(0);

  const load = useCallback(async () => {
    const ticket = ++latestLoad.current;
    const milestonesPromise = listMilestones(projectId).then(
      (list) => list,
      () => null,
    );
    try {
      const [loadedProject, loadedTasks, milestones] = await Promise.all([
        getProject(projectId),
        listProjectTasks(projectId, { mine }),
        milestonesPromise,
      ]);
      if (ticket !== latestLoad.current) return;
      setProject(loadedProject);
      setTasks(loadedTasks);
      if (milestones) {
        const names: Record<number, string> = {};
        milestones.forEach((m) => {
          names[m.id] = m.name;
        });
        setMilestoneNames(names);
      }
      setLoadError(null);
    } catch (error) {
      if (ticket !== latestLoad.current) return;
      if (error instanceof ApiError && error.status === 404) {
        setProject(null);
        setLoadError('Project not found.');
      } else {
        setLoadError(messageOf(error));
      }
    } finally {
      if (ticket === latestLoad.current) setLoaded(true);
    }
  }, [projectId, mine]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const onRefresh = async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  };

  const handleFailure = async (error: unknown, task: RowTask) => {
    if (error instanceof ApiError && error.status === 404) {
      setTasks((current) => current.filter((t) => t.id !== task.id));
      return;
    }
    if (error instanceof ApiError && error.status === 403) {
      setActionError(error.detail);
      await load();
      return;
    }
    setActionError(messageOf(error));
  };

  const toggle = async (task: RowTask) => {
    setActionError(null);
    try {
      const updated = await updateProjectTask(projectId, task.id, {
        status: task.status === 'done' ? 'backlog' : 'done',
      });
      setTasks((current) => current.map((t) => (t.id === updated.id ? updated : t)));
    } catch (error) {
      await handleFailure(error, task);
    }
  };

  const remove = async (task: RowTask) => {
    setActionError(null);
    try {
      await deleteProjectTask(projectId, task.id);
      setTasks((current) => current.filter((t) => t.id !== task.id));
    } catch (error) {
      await handleFailure(error, task);
    }
  };

  const changeMine = () => {
    setActionError(null);
    setMine((current) => !current);
  };

  const clearFilters = () => {
    setStatus(undefined);
    setShowDone(false);
    setMine(false);
  };

  const role = project?.role;
  const canAdd = role === 'owner' || role === 'manager' || role === 'member';
  const readOnly = role === 'viewer';
  const filterApplied = status !== undefined || showDone || mine;
  const errorText = actionError ?? loadError;

  const visible = tasks.filter((task) => {
    if (status !== undefined && task.status !== status) return false;
    if (!showDone && status !== 'done' && task.status === 'done') return false;
    return true;
  });

  const renderEmpty = () => {
    if (!loaded || errorText) return null;
    if (filterApplied) {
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
        <Text style={styles.emptyText}>No tasks in this project yet.</Text>
      </View>
    );
  };

  return (
    <SafeAreaView style={styles.screen}>
      <View style={styles.header}>
        <ActionButton label="Back" onPress={() => router.back()} />
        <Text accessibilityRole="header" style={styles.title}>
          Project tasks
        </Text>
        {project ? <Text style={styles.projectName}>{project.name}</Text> : null}
        {canAdd ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Add task"
            onPress={() => router.push(`/project/${projectId}/task/new`)}
            style={styles.add}
          >
            <Text style={styles.addText}>Add task</Text>
          </Pressable>
        ) : null}
      </View>
      <TaskFilters
        status={status}
        onStatusChange={setStatus}
        showDone={showDone}
        onShowDoneChange={setShowDone}
      >
        <Pressable
          accessibilityRole="checkbox"
          accessibilityLabel="Assigned to me"
          accessibilityState={{ checked: mine }}
          onPress={changeMine}
          style={styles.mine}
        >
          <View style={[styles.box, mine && styles.boxChecked]}>
            {mine ? <Text style={styles.tick}>✓</Text> : null}
          </View>
          <Text style={styles.mineText}>Assigned to me</Text>
        </Pressable>
      </TaskFilters>
      {errorText ? <Text style={styles.error}>{errorText}</Text> : null}
      <FlatList
        testID="project-task-list"
        data={visible}
        keyExtractor={(task) => String(task.id)}
        refreshing={refreshing}
        onRefresh={onRefresh}
        ListEmptyComponent={renderEmpty}
        renderItem={({ item }) => {
          const milestoneName =
            item.milestone_id !== null ? milestoneNames[item.milestone_id] : undefined;
          const extra = (
            <View>
              <Text style={styles.meta}>{`Priority ${priorityName(item.priority)}`}</Text>
              {item.assignee_email ? (
                <Text style={styles.meta}>{`Assigned to ${item.assignee_email}`}</Text>
              ) : null}
              {milestoneName ? <Text style={styles.meta}>{`Milestone ${milestoneName}`}</Text> : null}
              {item.tags.length > 0 ? (
                <Text style={styles.meta}>{`Tags: ${item.tags.join(', ')}`}</Text>
              ) : null}
              {item.blocked ? <Text style={styles.blocked}>Blocked</Text> : null}
            </View>
          );
          return (
            <TaskRow
              task={item}
              readOnly={readOnly}
              extra={extra}
              onOpen={(task) => router.push(`/project/${projectId}/task/${task.id}`)}
              onToggle={toggle}
              onDelete={remove}
            />
          );
        }}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#ffffff' },
  header: { paddingHorizontal: 12, paddingTop: 8, gap: 8 },
  title: { fontSize: 22, fontWeight: 'bold' },
  projectName: { fontSize: 16, color: '#444444' },
  add: {
    alignSelf: 'flex-start',
    backgroundColor: '#16a34a',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  addText: { color: '#ffffff', fontWeight: 'bold' },
  mine: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingVertical: 6 },
  box: {
    width: 20,
    height: 20,
    borderWidth: 1,
    borderColor: '#9a9a9a',
    borderRadius: 4,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#ffffff',
  },
  boxChecked: { backgroundColor: '#1a56db', borderColor: '#1a56db' },
  tick: { color: '#ffffff', fontSize: 14, lineHeight: 16 },
  mineText: { fontSize: 14, color: '#222222' },
  error: { color: '#c00000', paddingHorizontal: 12, paddingVertical: 6 },
  meta: { fontSize: 13, color: '#555555', marginTop: 2 },
  blocked: { fontSize: 13, color: '#c00000', fontWeight: '600', marginTop: 2 },
  empty: { padding: 24, alignItems: 'center', gap: 12 },
  emptyText: { fontSize: 16, color: '#555555' },
  clear: {
    borderWidth: 1,
    borderColor: '#2563eb',
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  clearText: { color: '#2563eb', fontWeight: '600' },
});