import type { ReactNode } from 'react'
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native'
import type { TaskStatus } from '../tasksApi'
import { isOverdue, priorityName } from '../labels'

export type RowTask = {
  id: number
  title: string
  status: TaskStatus
  priority: number
  due_date: string | null
}

type TaskRowProps = {
  task: RowTask
  readOnly?: boolean
  extra?: ReactNode
  onToggle: (task: RowTask) => void
  onOpen: (task: RowTask) => void
  onDelete: (task: RowTask) => void
}

export function TaskRow({ task, readOnly, extra, onToggle, onOpen, onDelete }: TaskRowProps) {
  const done = task.status === 'done'

  const confirmDelete = () => {
    Alert.alert('Delete task', `Delete "${task.title}"?`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => onDelete(task) },
    ])
  }

  return (
    <View style={styles.row}>
      <Pressable
        accessibilityRole="checkbox"
        accessibilityState={{ checked: done }}
        accessibilityLabel={task.title}
        onPress={readOnly ? undefined : () => onToggle(task)}
        style={styles.checkbox}
      >
        <Text style={styles.checkboxText}>{done ? '☑' : '☐'}</Text>
      </Pressable>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`Edit ${task.title}`}
        onPress={() => onOpen(task)}
        style={styles.body}
      >
        <Text style={[styles.title, done && styles.titleDone]}>{task.title}</Text>
        <Text style={styles.meta}>{`${priorityName(task.priority)} priority`}</Text>
        {task.due_date ? <Text style={styles.meta}>{`Due ${task.due_date}`}</Text> : null}
        {isOverdue(task) ? <Text style={styles.overdue}>Overdue</Text> : null}
        {extra}
      </Pressable>
      {readOnly ? null : (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={`Delete ${task.title}`}
          onPress={confirmDelete}
          style={styles.delete}
        >
          <Text style={styles.deleteText}>✕</Text>
        </Pressable>
      )}
    </View>
  )
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    paddingHorizontal: 12,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#ccc',
  },
  checkbox: { paddingRight: 10 },
  checkboxText: { fontSize: 24 },
  body: { flex: 1 },
  title: { fontSize: 16, fontWeight: '600' },
  titleDone: { textDecorationLine: 'line-through', color: '#888' },
  meta: { fontSize: 13, color: '#555', marginTop: 2 },
  overdue: { fontSize: 13, color: 'red', marginTop: 2 },
  delete: { padding: 8 },
  deleteText: { fontSize: 18, color: '#c00' },
})