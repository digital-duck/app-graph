// src/components/ProjectForm.tsx
import { useState } from 'react'
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native'
import {
  PROJECT_STATUSES,
  PROJECT_STATUS_NAMES,
  type ProjectInput,
  type ProjectStatus,
} from '../projectsApi'
import { DueDateField } from './DueDateField'

type ProjectFormProps = {
  initial?: ProjectInput
  submitLabel: string
  error?: string | null
  onSave: (input: ProjectInput) => void
  onCancel: () => void
}

export function ProjectForm({ initial, submitLabel, error, onSave, onCancel }: ProjectFormProps) {
  const [name, setName] = useState(initial?.name ?? '')
  const [description, setDescription] = useState(initial?.description ?? '')
  const [status, setStatus] = useState<ProjectStatus>(initial?.status ?? 'active')
  const [startDate, setStartDate] = useState<string | null>(initial?.start_date ?? null)
  const [dueDate, setDueDate] = useState<string | null>(initial?.due_date ?? null)
  const [nameMissing, setNameMissing] = useState(false)

  const submit = () => {
    const trimmedName = name.trim()
    if (trimmedName === '') {
      setNameMissing(true)
      return
    }
    setNameMissing(false)
    onSave({
      name: trimmedName,
      description: description.trim(),
      status,
      start_date: startDate,
      due_date: dueDate,
    })
  }

  return (
    <View style={styles.container}>
      <TextInput
        style={styles.input}
        placeholder="Name"
        accessibilityLabel="Name"
        value={name}
        onChangeText={setName}
      />
      {nameMissing && <Text style={styles.error}>A name is needed.</Text>}
      <TextInput
        style={[styles.input, styles.multiline]}
        placeholder="Description"
        accessibilityLabel="Description"
        value={description}
        onChangeText={setDescription}
        multiline
      />
      <View style={styles.statusRow}>
        {PROJECT_STATUSES.map((option) => {
          const selected = option === status
          return (
            <Pressable
              key={option}
              accessibilityRole="radio"
              accessibilityLabel={PROJECT_STATUS_NAMES[option]}
              accessibilityState={{ selected }}
              onPress={() => setStatus(option)}
              style={[styles.chip, selected && styles.chipSelected]}
            >
              <Text style={selected ? styles.chipTextSelected : styles.chipText}>
                {PROJECT_STATUS_NAMES[option]}
              </Text>
            </Pressable>
          )
        })}
      </View>
      <DueDateField label="start date" value={startDate} onChange={setStartDate} />
      <DueDateField label="due date" value={dueDate} onChange={setDueDate} />
      {error ? <Text style={styles.error}>{error}</Text> : null}
      <View style={styles.actions}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={submitLabel}
          onPress={submit}
          style={styles.submit}
        >
          <Text style={styles.submitText}>{submitLabel}</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Cancel"
          onPress={onCancel}
          style={styles.cancel}
        >
          <Text style={styles.cancelText}>Cancel</Text>
        </Pressable>
      </View>
    </View>
  )
}

const styles = StyleSheet.create({
  container: {
    gap: 12,
    padding: 16,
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
    minHeight: 80,
    textAlignVertical: 'top',
  },
  statusRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  chip: {
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 16,
    backgroundColor: '#e5e7eb',
  },
  chipSelected: {
    backgroundColor: '#2563eb',
  },
  chipText: {
    fontSize: 14,
    color: '#111827',
  },
  chipTextSelected: {
    fontSize: 14,
    color: '#ffffff',
  },
  error: {
    color: '#b91c1c',
    fontSize: 14,
  },
  actions: {
    flexDirection: 'row',
    gap: 8,
  },
  submit: {
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 6,
    backgroundColor: '#2563eb',
  },
  submitText: {
    color: '#ffffff',
    fontSize: 16,
  },
  cancel: {
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
  },
  cancelText: {
    fontSize: 16,
  },
})