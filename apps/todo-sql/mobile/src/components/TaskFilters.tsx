import type { ReactNode } from 'react'
import { Pressable, StyleSheet, Text, View } from 'react-native'
import type { TaskStatus } from '../tasksApi'
import { STATUSES, STATUS_NAMES } from '../labels'

type TaskFiltersProps = {
  status: TaskStatus | undefined
  onStatusChange: (status: TaskStatus | undefined) => void
  showDone: boolean
  onShowDoneChange: (showDone: boolean) => void
  children?: ReactNode
}

const OPTIONS: { label: string; value: TaskStatus | undefined }[] = [
  { label: 'All', value: undefined },
  ...STATUSES.map((value) => ({ label: STATUS_NAMES[value], value })),
]

export function TaskFilters({
  status,
  onStatusChange,
  showDone,
  onShowDoneChange,
  children,
}: TaskFiltersProps): React.JSX.Element {
  return (
    <View style={styles.container}>
      <View style={styles.row} accessibilityRole="radiogroup">
        {OPTIONS.map((option) => {
          const selected = option.value === status
          return (
            <Pressable
              key={option.label}
              accessibilityRole="radio"
              accessibilityLabel={option.label}
              accessibilityState={{ selected }}
              onPress={() => onStatusChange(option.value)}
              style={[styles.chip, selected && styles.chipSelected]}
            >
              <Text style={[styles.chipText, selected && styles.chipTextSelected]}>
                {option.label}
              </Text>
            </Pressable>
          )
        })}
      </View>
      <Pressable
        accessibilityRole="checkbox"
        accessibilityLabel="Show done tasks"
        accessibilityState={{ checked: showDone }}
        onPress={() => onShowDoneChange(!showDone)}
        style={styles.checkbox}
      >
        <View style={[styles.box, showDone && styles.boxChecked]}>
          {showDone ? <Text style={styles.tick}>✓</Text> : null}
        </View>
        <Text style={styles.checkboxText}>Show done</Text>
      </Pressable>
      {children}
    </View>
  )
}

const styles = StyleSheet.create({
  container: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    gap: 8,
  },
  row: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#9ca3af',
    backgroundColor: '#ffffff',
  },
  chipSelected: {
    backgroundColor: '#2563eb',
    borderColor: '#2563eb',
  },
  chipText: {
    color: '#374151',
    fontSize: 14,
  },
  chipTextSelected: {
    color: '#ffffff',
    fontWeight: '600',
  },
  checkbox: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingVertical: 4,
  },
  box: {
    width: 22,
    height: 22,
    borderRadius: 4,
    borderWidth: 1,
    borderColor: '#9ca3af',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#ffffff',
  },
  boxChecked: {
    backgroundColor: '#2563eb',
    borderColor: '#2563eb',
  },
  tick: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '700',
  },
  checkboxText: {
    fontSize: 14,
    color: '#374151',
  },
})