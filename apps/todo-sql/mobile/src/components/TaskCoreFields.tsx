import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native'
import type { TaskStatus } from '../tasksApi'
import { PRIORITIES, PRIORITY_NAMES, STATUSES, STATUS_NAMES } from '../labels'
import { DueDateField } from './DueDateField'

export type CoreValue = {
  title: string
  description: string
  status: TaskStatus
  priority: number
  due_date: string | null
}

type TaskCoreFieldsProps = {
  value: CoreValue
  onChange: (next: CoreValue) => void
  readOnly?: boolean
}

export function TaskCoreFields({ value, onChange, readOnly = false }: TaskCoreFieldsProps) {
  return (
    <View style={styles.container}>
      <TextInput
        style={styles.input}
        placeholder="Title"
        accessibilityLabel="Title"
        value={value.title}
        editable={!readOnly}
        onChangeText={(title) => onChange({ ...value, title })}
      />
      <TextInput
        style={[styles.input, styles.multiline]}
        placeholder="Description"
        accessibilityLabel="Description"
        multiline
        value={value.description}
        editable={!readOnly}
        onChangeText={(description) => onChange({ ...value, description })}
      />
      <View style={styles.group}>
        {STATUSES.map((status) => {
          const selected = status === value.status
          return (
            <Pressable
              key={status}
              accessibilityRole="radio"
              accessibilityLabel={STATUS_NAMES[status]}
              accessibilityState={{ selected }}
              onPress={() => {
                if (!readOnly) onChange({ ...value, status })
              }}
              style={[styles.option, selected && styles.optionSelected]}
            >
              <Text style={selected ? styles.optionTextSelected : styles.optionText}>
                {STATUS_NAMES[status]}
              </Text>
            </Pressable>
          )
        })}
      </View>
      <View style={styles.group}>
        {PRIORITIES.map((priority) => {
          const selected = priority === value.priority
          return (
            <Pressable
              key={priority}
              accessibilityRole="radio"
              accessibilityLabel={PRIORITY_NAMES[priority]}
              accessibilityState={{ selected }}
              onPress={() => {
                if (!readOnly) onChange({ ...value, priority })
              }}
              style={[styles.option, selected && styles.optionSelected]}
            >
              <Text style={selected ? styles.optionTextSelected : styles.optionText}>
                {PRIORITY_NAMES[priority]}
              </Text>
            </Pressable>
          )
        })}
      </View>
      <DueDateField
        value={value.due_date}
        onChange={(due_date) => {
          if (!readOnly) onChange({ ...value, due_date })
        }}
      />
    </View>
  )
}

const styles = StyleSheet.create({
  container: {
    gap: 12,
  },
  input: {
    borderWidth: 1,
    borderColor: '#d1d5db',
    borderRadius: 6,
    paddingVertical: 8,
    paddingHorizontal: 12,
    fontSize: 16,
  },
  multiline: {
    minHeight: 96,
    textAlignVertical: 'top',
  },
  group: {
    flexDirection: 'row',
    gap: 8,
  },
  option: {
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
  },
  optionSelected: {
    backgroundColor: '#2563eb',
  },
  optionText: {
    fontSize: 14,
    color: '#111827',
  },
  optionTextSelected: {
    fontSize: 14,
    color: '#ffffff',
  },
})