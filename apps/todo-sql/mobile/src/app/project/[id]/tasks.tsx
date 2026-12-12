import { useCallback, useRef, useState } from 'react'
import { FlatList, Pressable, StyleSheet, Text, View } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { useFocusEffect, useLocalSearchParams, useRouter } from 'expo-router'
import { ApiError } from '../../../http'
import { getProject, type Project } from '../../../projectsApi'
import { listMilestones, type Milestone } from '../../../teamApi'
import {
  deleteProjectTask,
  listProjectTasks,
  updateProjectTask,
  type ProjectTask,
} from '../../../projectTasksApi'
import type { TaskStatus } from '../../../tasksApi'
import { STATUS_NAMES } from '../../../labels'
import { TaskRow, type RowTask } from '../../../components/TaskRow'
import { TaskFilters } from '../../../components/TaskFilters'

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

function statusOf(error: unknown): number | undefined {
  return error instanceof ApiError ? error.status : undefined
}

export default function ProjectTasks(): React.JSX.Element {
  const router = useRouter()
  const { id } = useLocalSearchParams<{ id: string }>()
  const projectId = Number(id)

  const [project, setProject] = useState<Project | null>(null)
  const [milestones, setMilestones] = useState<Milestone[]>([])
  const [tasks, setTasks] = useState<ProjectTask[]>([])
  const [error, setError] = useState<string | null>(null)
  const [notFound, setNotFound] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [status, setStatus] = useState<TaskStatus | undefined>(undefined)
  const [showDone, setShowDone] = useState(false)
  const [mine, setMine] = useState(false)
  const latestRequest = useRef(0)

  const load = useCallback(async () => {
    const requestId = ++latestRequest.current
    try {
      const [loadedProject, loadedMilestones, loadedTasks] = await Promise.all([
        getProject(projectId),
        listMilestones(projectId).catch((): Milestone[] => []),
        listProjectTasks(projectId, { mine }),
      ])
      if (requestId !== latestRequest.current) return
      setProject(loadedProject)
      setMilestones(loadedMilestones)
      setTasks(loadedTasks)
      setNotFound(false)
      setError(null)
    } catch (failure) {
      if (requestId !== latestRequest.current) return
      if (statusOf(failure) === 404) {
        setNotFound(true)
        setError(null)
      } else {
        setNotFound(false)
        setError(messageOf(failure))
      }
    } finally {
      if (requestId === latestRequest.current) setLoaded(true)
    }
  }, [projectId, mine])

  useFocusEffect(
    useCallback(() => {
      void load()
    }, [load]),
  )

  const onRefresh = async () => {
    setRefreshing(true)
    await load()
    setRefreshing(false)
  }

  const removeFromList = (taskId: number) => {
    setTasks((current) => current.filter((task) => task.id !== taskId))
  }

  const handleMutationFailure = (failure: unknown, taskId: number) => {
    const code = statusOf(failure)
    if (code === 404) {
      removeFromList(taskId)
      return
    }
    if (code === 403 && failure instanceof ApiError) {
      const detail = failure.detail
      void load().then(() => setError(detail))
      return
    }
    setError(messageOf(failure))
  }

  const onToggle = async (task: RowTask) => {
    const next: TaskStatus = task.status === 'done' ? 'backlog' : 'done'
    try {
      const updated = await updateProjectTask(projectId, task.id, { status: next })
      setError(null)
      setTasks((current) => current.map((item) => (item.id === task.id ? updated : item)))
    } catch (failure) {
      handleMutationFailure(failure, task.id)
    }
  }

  const onDelete = async (task: RowTask) => {
    try {
      await deleteProjectTask(projectId, task.id)
      setError(null)
      removeFromList(task.id)
    } catch (failure) {
      handleMutationFailure(failure, task.id)
    }
  }

  const clearFilters = () => {
    setStatus(undefined)
    setShowDone(false)
    setMine(false)
  }

  const role = project?.role
  const canAdd = role === 'owner' || role === 'manager' || role === 'member'
  const readOnly = role === 'viewer'
  const filterApplied = status !== undefined || showDone || mine

  const visibleTasks = tasks.filter((task) => {
    if (status !== undefined && task.status !== status) return false
    if (task.status === 'done' && !showDone && status !== 'done') return false
    return true
  })

  const milestoneName = (milestoneId: number | null): string | undefined =>
    milestoneId === null
      ? undefined
      : milestones.find((milestone) => milestone.id === milestoneId)?.name

  const renderItem = ({ item }: { item: ProjectTask }) => {
    const milestone = milestoneName(item.milestone_id)
    return (
      <TaskRow
        task={item}
        readOnly={readOnly}
        onToggle={onToggle}
        onOpen={(task) => router.push(`/project/${projectId}/task/${task.id}`)}
        onDelete={onDelete}
        extra={
          <View>
            <Text style={styles.meta}>{`Status: ${STATUS_NAMES[item.status]}`}</Text>
            {item.assignee_email ? (
              <Text style={styles.meta}>{`Assigned to ${item.assignee_email}`}</Text>
            ) : null}
            {milestone ? <Text style={styles.meta}>{`Milestone ${milestone}`}</Text> : null}
            {item.tags.length > 0 ? (
              <Text style={styles.meta}>{`Tags: ${item.tags.join(', ')}`}</Text>
            ) : null}
            {item.blocked ? <Text style={styles.blocked}>Blocked</Text> : null}
          </View>
        }
      />
    )
  }

  const empty =
    loaded && !error ? (
      filterApplied ? (
        <View style={styles.empty}>
          <Text>Nothing matches.</Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Clear filters"
            onPress={clearFilters}
            style={styles.button}
          >
            <Text style={styles.buttonText}>Clear filters</Text>
          </Pressable>
        </View>
      ) : (
        <View style={styles.empty}>
          <Text>No tasks in this project yet.</Text>
        </View>
      )
    ) : undefined

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Back"
          onPress={() => router.back()}
          style={styles.button}
        >
          <Text style={styles.buttonText}>Back</Text>
        </Pressable>
        <Text accessibilityRole="header" style={styles.title}>
          Project tasks
        </Text>
        {project ? <Text style={styles.projectName}>{project.name}</Text> : null}
        {canAdd ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Add task"
            onPress={() => router.push(`/project/${projectId}/task/new`)}
            style={styles.button}
          >
            <Text style={styles.buttonText}>Add task</Text>
          </Pressable>
        ) : null}
      </View>
      {notFound ? (
        <Text style={styles.message}>Project not found.</Text>
      ) : (
        <>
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
              onPress={() => setMine((current) => !current)}
              style={styles.mineToggle}
            >
              <View style={[styles.box, mine && styles.boxChecked]}>
                {mine ? <Text style={styles.tick}>✓</Text> : null}
              </View>
              <Text>Assigned to me</Text>
            </Pressable>
          </TaskFilters>
          {error ? <Text style={styles.error}>{error}</Text> : null}
          <FlatList
            testID="project-task-list"
            data={visibleTasks}
            keyExtractor={(task) => String(task.id)}
            renderItem={renderItem}
            refreshing={refreshing}
            onRefresh={onRefresh}
            ListEmptyComponent={empty}
          />
        </>
      )}
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#fff' },
  header: { paddingHorizontal: 16, paddingVertical: 8, gap: 6, alignItems: 'flex-start' },
  title: { fontSize: 22, fontWeight: '700' },
  projectName: { fontSize: 16, color: '#374151' },
  button: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 6,
    backgroundColor: '#2563eb',
  },
  buttonText: { color: '#fff', fontWeight: '600' },
  mineToggle: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingVertical: 4 },
  box: {
    width: 22,
    height: 22,
    borderRadius: 4,
    borderWidth: 1,
    borderColor: '#9ca3af',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#fff',
  },
  boxChecked: { backgroundColor: '#2563eb', borderColor: '#2563eb' },
  tick: { color: '#fff', fontSize: 14, fontWeight: '700' },
  meta: { fontSize: 13, color: '#555', marginTop: 2 },
  blocked: { fontSize: 13, color: '#c00', marginTop: 2 },
  error: { color: '#c00', paddingHorizontal: 16, paddingVertical: 8 },
  message: { paddingHorizontal: 16, paddingVertical: 12 },
  empty: { padding: 16, alignItems: 'flex-start', gap: 8 },
})