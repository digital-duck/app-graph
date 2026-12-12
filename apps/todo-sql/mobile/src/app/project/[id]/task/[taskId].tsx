import { useCallback, useEffect, useState } from 'react'
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { ApiError } from '../../../../http'
import { getProject } from '../../../../projectsApi'
import type { Role } from '../../../../projectsApi'
import { getProjectTask, updateProjectTask } from '../../../../projectTasksApi'
import type { ProjectTask, ProjectTaskChanges } from '../../../../projectTasksApi'
import { listMembers, listMilestones } from '../../../../teamApi'
import type { Member, Milestone } from '../../../../teamApi'
import { ProjectTaskFields } from '../../../../components/ProjectTaskFields'
import type { ProjectTaskValue } from '../../../../components/ProjectTaskFields'

function first(param: string | string[] | undefined): string {
  return Array.isArray(param) ? (param[0] ?? '') : (param ?? '')
}

function splitTags(text: string): string[] {
  return text
    .split(',')
    .map((tag) => tag.trim())
    .filter((tag) => tag.length > 0)
}

function sameList(a: string[], b: string[]): boolean {
  return a.length === b.length && a.every((item, index) => item === b[index])
}

function toValue(task: ProjectTask): ProjectTaskValue {
  return {
    title: task.title,
    description: task.description,
    status: task.status,
    priority: task.priority,
    due_date: task.due_date,
    assignee_id: task.assignee_id,
    milestone_id: task.milestone_id,
    tags: task.tags.join(', '),
  }
}

function describe(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message
  }
  return error instanceof Error ? error.message : String(error)
}

export default function EditProjectTask() {
  const params = useLocalSearchParams<{ id?: string | string[]; taskId?: string | string[] }>()
  const router = useRouter()
  const idText = first(params.id)
  const taskIdText = first(params.taskId)
  const projectId = Number(idText)
  const taskId = Number(taskIdText)

  const [loading, setLoading] = useState(true)
  const [role, setRole] = useState<Role | null>(null)
  const [members, setMembers] = useState<Member[]>([])
  const [milestones, setMilestones] = useState<Milestone[]>([])
  const [task, setTask] = useState<ProjectTask | null>(null)
  const [value, setValue] = useState<ProjectTaskValue | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    let cancelled = false
    const load = async () => {
      try {
        const [project, memberList, milestoneList, loaded] = await Promise.all([
          getProject(projectId),
          listMembers(projectId).catch((): Member[] => []),
          listMilestones(projectId).catch((): Milestone[] => []),
          getProjectTask(projectId, taskId),
        ])
        if (cancelled) return
        if (loaded === null) {
          router.back()
          return
        }
        setRole(project.role)
        setMembers(memberList)
        setMilestones(milestoneList)
        setTask(loaded)
        setValue(toValue(loaded))
        setLoading(false)
      } catch (loadError) {
        if (cancelled) return
        setError(describe(loadError))
        setLoading(false)
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [projectId, taskId, router])

  const save = useCallback(async () => {
    if (!task || !value || saving) return
    const title = value.title.trim()
    if (title.length === 0) {
      setError('A title is needed.')
      return
    }
    const description = value.description.trim()
    const tags = splitTags(value.tags)
    const dueDate = value.due_date && value.due_date.trim().length > 0 ? value.due_date.trim() : null

    const changes: ProjectTaskChanges = {}
    if (title !== task.title) changes.title = title
    if (description !== task.description) changes.description = description
    if (value.status !== task.status) changes.status = value.status
    if (value.priority !== task.priority) changes.priority = value.priority
    if (dueDate !== task.due_date) changes.due_date = dueDate
    if (value.assignee_id !== task.assignee_id) changes.assignee_id = value.assignee_id
    if (value.milestone_id !== task.milestone_id) changes.milestone_id = value.milestone_id
    if (!sameList(tags, task.tags)) changes.tags = tags

    if (Object.keys(changes).length === 0) {
      router.back()
      return
    }

    setError(null)
    setSaving(true)
    try {
      await updateProjectTask(projectId, taskId, changes)
      router.back()
    } catch (saveError) {
      setSaving(false)
      if (saveError instanceof ApiError && saveError.status === 404) {
        router.back()
        return
      }
      setError(describe(saveError))
      if (saveError instanceof ApiError && saveError.status === 403) {
        try {
          const project = await getProject(projectId)
          setRole(project.role)
        } catch {
          // the 403 detail is already shown; a failed role refresh keeps the old role
        }
      }
    }
  }, [task, value, saving, router, projectId, taskId])

  const readOnly = role === 'viewer'

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text accessibilityRole="header" style={styles.heading}>
          Edit project task
        </Text>
        {!loading && value ? (
          <View style={styles.form}>
            <ProjectTaskFields
              value={value}
              onChange={setValue}
              members={members}
              milestones={milestones}
              readOnly={readOnly}
            />
            {error ? <Text style={styles.error}>{error}</Text> : null}
            <View style={styles.actions}>
              {!readOnly ? (
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel="Save"
                  disabled={saving}
                  onPress={() => void save()}
                  style={[styles.button, styles.primary]}
                >
                  <Text style={styles.primaryText}>Save</Text>
                </Pressable>
              ) : null}
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Cancel"
                onPress={() => router.back()}
                style={[styles.button, styles.secondary]}
              >
                <Text style={styles.secondaryText}>Cancel</Text>
              </Pressable>
            </View>
          </View>
        ) : null}
        {!loading && !value && error ? <Text style={styles.error}>{error}</Text> : null}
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
    gap: 16,
  },
  heading: {
    fontSize: 22,
    fontWeight: '700',
    color: '#111827',
  },
  form: {
    gap: 16,
  },
  error: {
    color: '#b91c1c',
    fontSize: 14,
  },
  actions: {
    flexDirection: 'row',
    gap: 12,
  },
  button: {
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 6,
  },
  primary: {
    backgroundColor: '#2563eb',
  },
  primaryText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
  },
  secondary: {
    backgroundColor: '#e5e7eb',
  },
  secondaryText: {
    color: '#111827',
    fontSize: 16,
  },
})