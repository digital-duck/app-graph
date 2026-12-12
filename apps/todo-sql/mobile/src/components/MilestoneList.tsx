import { useEffect, useState } from 'react'
import { Alert, Pressable, StyleSheet, Text, TextInput, View } from 'react-native'
import { ApiError } from '../http'
import type { Role } from '../projectsApi'
import {
  createMilestone,
  deleteMilestone,
  listMilestones,
  updateMilestone,
  type Milestone,
} from '../teamApi'
import { DueDateField } from './DueDateField'

type MilestoneListProps = { projectId: number; role: Role }

function failureText(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message
  }
  return error instanceof Error ? error.message : String(error)
}

function loadFailureText(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

export function MilestoneList({ projectId, role }: MilestoneListProps) {
  const [milestones, setMilestones] = useState<Milestone[]>([])
  const [loadError, setLoadError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editName, setEditName] = useState('')
  const [editDue, setEditDue] = useState<string | null>(null)
  const [newName, setNewName] = useState('')
  const [newDue, setNewDue] = useState<string | null>(null)

  const canEdit = role === 'owner' || role === 'manager'

  useEffect(() => {
    let cancelled = false
    listMilestones(projectId)
      .then((items) => {
        if (!cancelled) {
          setMilestones(items)
          setLoadError(null)
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) setLoadError(loadFailureText(error))
      })
    return () => {
      cancelled = true
    }
  }, [projectId])

  const startEdit = (milestone: Milestone) => {
    setActionError(null)
    setEditingId(milestone.id)
    setEditName(milestone.name)
    setEditDue(milestone.due_date)
  }

  const saveEdit = async (milestone: Milestone) => {
    try {
      const saved = await updateMilestone(projectId, milestone.id, {
        name: editName,
        due_date: editDue,
      })
      setMilestones((current) => current.map((item) => (item.id === saved.id ? saved : item)))
      setEditingId(null)
      setActionError(null)
    } catch (error) {
      setActionError(failureText(error))
    }
  }

  const confirmDelete = (milestone: Milestone) => {
    Alert.alert('Delete milestone', `Delete "${milestone.name}"?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          try {
            await deleteMilestone(projectId, milestone.id)
            setMilestones((current) => current.filter((item) => item.id !== milestone.id))
            setActionError(null)
          } catch (error) {
            setActionError(failureText(error))
          }
        },
      },
    ])
  }

  const addMilestone = async () => {
    const name = newName.trim()
    if (name.length === 0) {
      setActionError('A milestone name is needed.')
      return
    }
    try {
      const created = await createMilestone(projectId, { name, due_date: newDue })
      setMilestones((current) => [...current, created])
      setNewName('')
      setNewDue(null)
      setActionError(null)
    } catch (error) {
      setActionError(failureText(error))
    }
  }

  return (
    <View style={styles.container}>
      <Text accessibilityRole="header" style={styles.header}>
        Milestones
      </Text>
      {loadError !== null && <Text style={styles.error}>{loadError}</Text>}
      {loadError === null && milestones.length === 0 && (
        <Text style={styles.empty}>No milestones yet.</Text>
      )}
      {milestones.map((milestone) =>
        editingId === milestone.id ? (
          <View key={milestone.id} style={styles.row}>
            <TextInput
              accessibilityLabel="Milestone name"
              value={editName}
              onChangeText={setEditName}
              style={styles.input}
            />
            <DueDateField value={editDue} onChange={setEditDue} label="milestone due date" />
            <View style={styles.actions}>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Save milestone"
                onPress={() => saveEdit(milestone)}
                style={styles.button}
              >
                <Text>Save milestone</Text>
              </Pressable>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Cancel milestone edit"
                onPress={() => setEditingId(null)}
                style={styles.button}
              >
                <Text>Cancel milestone edit</Text>
              </Pressable>
            </View>
          </View>
        ) : (
          <View key={milestone.id} style={styles.row}>
            <Text style={styles.name}>{milestone.name}</Text>
            {milestone.due_date !== null && <Text>{`Due ${milestone.due_date}`}</Text>}
            <Text>{`${milestone.done_count} of ${milestone.task_count} tasks`}</Text>
            {canEdit && (
              <View style={styles.actions}>
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel={`Edit ${milestone.name}`}
                  onPress={() => startEdit(milestone)}
                  style={styles.button}
                >
                  <Text>Edit</Text>
                </Pressable>
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel={`Delete ${milestone.name}`}
                  onPress={() => confirmDelete(milestone)}
                  style={styles.button}
                >
                  <Text>Delete</Text>
                </Pressable>
              </View>
            )}
          </View>
        ),
      )}
      {canEdit && (
        <View style={styles.addForm}>
          <TextInput
            placeholder="New milestone"
            accessibilityLabel="New milestone"
            value={newName}
            onChangeText={setNewName}
            style={styles.input}
          />
          <DueDateField value={newDue} onChange={setNewDue} label="milestone due date" />
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Add milestone"
            onPress={addMilestone}
            style={styles.button}
          >
            <Text>Add milestone</Text>
          </Pressable>
        </View>
      )}
      {actionError !== null && <Text style={styles.error}>{actionError}</Text>}
    </View>
  )
}

const styles = StyleSheet.create({
  container: {
    gap: 8,
  },
  header: {
    fontSize: 20,
    fontWeight: '600',
  },
  empty: {
    color: '#6b7280',
  },
  row: {
    gap: 4,
    paddingVertical: 8,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#d1d5db',
  },
  name: {
    fontSize: 16,
    fontWeight: '500',
  },
  actions: {
    flexDirection: 'row',
    gap: 8,
  },
  addForm: {
    gap: 8,
    paddingTop: 8,
  },
  input: {
    borderWidth: 1,
    borderColor: '#d1d5db',
    borderRadius: 6,
    paddingVertical: 8,
    paddingHorizontal: 10,
    fontSize: 16,
  },
  button: {
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
    alignSelf: 'flex-start',
  },
  error: {
    color: '#b91c1c',
  },
})