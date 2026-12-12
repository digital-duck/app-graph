import { useEffect, useState } from 'react'
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { ApiError } from '../../../../http'
import { createProjectTask } from '../../../../projectTasksApi'
import { listMembers, listMilestones } from '../../../../teamApi'
import type { Member, Milestone } from '../../../../teamApi'
import { ProjectTaskFields } from '../../../../components/ProjectTaskFields'
import type { ProjectTaskValue } from '../../../../components/ProjectTaskFields'

const EMPTY_VALUE: ProjectTaskValue = {
  title: '',
  description: '',
  status: 'backlog',
  priority: 2,
  due_date: null,
  assignee_id: null,
  milestone_id: null,
  tags: '',
}

export default function NewProjectTask() {
  const router = useRouter()
  const params = useLocalSearchParams<{ id: string }>()
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id
  const projectId = Number(rawId)

  const [value, setValue] = useState<ProjectTaskValue>(EMPTY_VALUE)
  const [members, setMembers] = useState<Member[]>([])
  const [milestones, setMilestones] = useState<Milestone[]>([])
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    let active = true
    listMembers(projectId)
      .then((list) => {
        if (active) setMembers(list)
      })
      .catch(() => {})
    listMilestones(projectId)
      .then((list) => {
        if (active) setMilestones(list)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [projectId])

  const create = async () => {
    const title = value.title.trim()
    if (title.length === 0) {
      setError('A title is needed.')
      return
    }
    setError(null)
    setSaving(true)
    try {
      await createProjectTask(projectId, {
        title,
        description: value.description.trim(),
        status: value.status,
        priority: value.priority,
        due_date: value.due_date,
        assignee_id: value.assignee_id,
        milestone_id: value.milestone_id,
        tags: value.tags
          .split(',')
          .map((tag) => tag.trim())
          .filter((tag) => tag.length > 0),
      })
      router.back()
    } catch (e) {
      if (e instanceof ApiError) {
        setError(e.status !== undefined ? e.detail : e.message)
      } else {
        setError(e instanceof Error ? e.message : String(e))
      }
      setSaving(false)
    }
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Text accessibilityRole="header" style={styles.heading}>
          New project task
        </Text>
        <ProjectTaskFields
          value={value}
          onChange={setValue}
          members={members}
          milestones={milestones}
        />
        {error !== null && <Text style={styles.error}>{error}</Text>}
        <View style={styles.actions}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Create task"
            onPress={create}
            disabled={saving}
            style={[styles.button, styles.primary, saving && styles.disabled]}
          >
            <Text style={styles.primaryText}>Create task</Text>
          </Pressable>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Cancel"
            onPress={() => router.back()}
            style={[styles.button, styles.secondary]}
          >
            <Text style={styles.secondaryText}>Cancel</Text>
          </Pressable>
        </View>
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
  error: {
    color: '#b91c1c',
    fontSize: 14,
  },
  actions: {
    flexDirection: 'row',
    gap: 12,
  },
  button: {
    paddingVertical: 12,
    paddingHorizontal: 20,
    borderRadius: 6,
    alignItems: 'center',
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
  disabled: {
    opacity: 0.6,
  },
})