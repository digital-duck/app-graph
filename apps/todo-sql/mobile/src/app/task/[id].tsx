import { useCallback, useEffect, useRef, useState } from 'react'
import { Pressable, ScrollView, StyleSheet, Text } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { ApiError } from '../../http'
import { getPersonalTask, moveTaskToProject, updateTask } from '../../tasksApi'
import type { Task, TaskChanges } from '../../tasksApi'
import { listProjects } from '../../projectsApi'
import type { Project } from '../../projectsApi'
import { TaskCoreFields } from '../../components/TaskCoreFields'
import type { CoreValue } from '../../components/TaskCoreFields'

function describe(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message
  }
  return error instanceof Error ? error.message : String(error)
}

function statusOf(error: unknown): number | undefined {
  return error instanceof ApiError ? error.status : undefined
}

function toValue(task: Task): CoreValue {
  return {
    title: task.title,
    description: task.description,
    status: task.status,
    priority: task.priority,
    due_date: task.due_date,
  }
}

export default function EditTask() {
  const router = useRouter()
  const params = useLocalSearchParams<{ id: string }>()
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id
  const id = Number(rawId)

  const [task, setTask] = useState<Task | null>(null)
  const [value, setValue] = useState<CoreValue | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [titleError, setTitleError] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const [projects, setProjects] = useState<Project[] | null>(null)
  const [projectsError, setProjectsError] = useState<string | null>(null)
  const [moveError, setMoveError] = useState<string | null>(null)
  const [moving, setMoving] = useState(false)
  const projectsRequested = useRef(false)

  useEffect(() => {
    let cancelled = false
    getPersonalTask(id)
      .then((loaded) => {
        if (cancelled) return
        if (loaded === null) {
          router.back()
          return
        }
        setTask(loaded)
        setValue(toValue(loaded))
      })
      .catch((error: unknown) => {
        if (!cancelled) setLoadError(describe(error))
      })
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id])

  const save = useCallback(async () => {
    if (!task || !value || saving) return
    if (value.title.trim().length === 0) {
      setTitleError(true)
      return
    }
    setTitleError(false)
    setSaveError(null)

    const changes: TaskChanges = {}
    const title = value.title.trim()
    const description = value.description.trim()
    if (title !== task.title) changes.title = title
    if (description !== task.description) changes.description = description
    if (value.status !== task.status) changes.status = value.status
    if (value.priority !== task.priority) changes.priority = value.priority
    const due = value.due_date && value.due_date.length > 0 ? value.due_date : null
    if (due !== task.due_date) changes.due_date = due

    if (Object.keys(changes).length === 0) {
      router.back()
      return
    }

    setSaving(true)
    try {
      await updateTask(id, changes)
      router.back()
    } catch (error) {
      if (statusOf(error) === 404) {
        router.back()
        return
      }
      setSaveError(describe(error))
    } finally {
      setSaving(false)
    }
  }, [task, value, saving, id, router])

  const showProjects = useCallback(async () => {
    if (projectsRequested.current) return
    projectsRequested.current = true
    setProjectsError(null)
    try {
      setProjects(await listProjects())
    } catch (error) {
      setProjectsError(error instanceof Error ? error.message : String(error))
    }
  }, [])

  const moveTo = useCallback(
    async (project: Project) => {
      if (moving) return
      setMoving(true)
      setMoveError(null)
      try {
        await moveTaskToProject(id, project.id)
        router.back()
      } catch (error) {
        setMoveError(describe(error))
      } finally {
        setMoving(false)
      }
    },
    [id, moving, router],
  )

  const movable = projects ? projects.filter((project) => project.role !== 'viewer') : null

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Text accessibilityRole="header" style={styles.heading}>
          Edit task
        </Text>
        {loadError !== null && <Text style={styles.error}>{loadError}</Text>}
        {value !== null && (
          <>
            <TaskCoreFields value={value} onChange={setValue} />
            {titleError && <Text style={styles.error}>A title is needed.</Text>}
            {saveError !== null && <Text style={styles.error}>{saveError}</Text>}
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Save"
              onPress={save}
              style={styles.primary}
            >
              <Text style={styles.primaryText}>Save</Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Cancel"
              onPress={() => router.back()}
              style={styles.secondary}
            >
              <Text style={styles.secondaryText}>Cancel</Text>
            </Pressable>

            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Move to project"
              onPress={showProjects}
              style={styles.secondary}
            >
              <Text style={styles.secondaryText}>Move to project</Text>
            </Pressable>
            {projectsError !== null && <Text style={styles.error}>{projectsError}</Text>}
            {movable !== null && movable.length === 0 && (
              <Text style={styles.note}>No project where you can add tasks.</Text>
            )}
            {movable !== null &&
              movable.map((project) => (
                <Pressable
                  key={project.id}
                  accessibilityRole="button"
                  accessibilityLabel={`Move to ${project.name}`}
                  onPress={() => moveTo(project)}
                  style={styles.secondary}
                >
                  <Text style={styles.secondaryText}>{project.name}</Text>
                </Pressable>
              ))}
            {moveError !== null && <Text style={styles.error}>{moveError}</Text>}
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  content: {
    padding: 16,
    gap: 12,
  },
  heading: {
    fontSize: 24,
    fontWeight: '700',
    color: '#111827',
  },
  error: {
    color: '#b91c1c',
    fontSize: 14,
  },
  note: {
    color: '#4b5563',
    fontSize: 14,
  },
  primary: {
    backgroundColor: '#2563eb',
    borderRadius: 6,
    paddingVertical: 12,
    alignItems: 'center',
  },
  primaryText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
  },
  secondary: {
    backgroundColor: '#e5e7eb',
    borderRadius: 6,
    paddingVertical: 12,
    alignItems: 'center',
  },
  secondaryText: {
    color: '#111827',
    fontSize: 16,
  },
})