import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native'
import type { Member, Milestone } from '../teamApi'
import { TaskCoreFields } from './TaskCoreFields'
import type { CoreValue } from './TaskCoreFields'

export type ProjectTaskValue = CoreValue & {
  assignee_id: number | null
  milestone_id: number | null
  tags: string
}

type ProjectTaskFieldsProps = {
  value: ProjectTaskValue
  onChange: (next: ProjectTaskValue) => void
  members: Member[]
  milestones: Milestone[]
  readOnly?: boolean
}

export function ProjectTaskFields({
  value,
  onChange,
  members,
  milestones,
  readOnly = false,
}: ProjectTaskFieldsProps) {
  const change = (patch: Partial<ProjectTaskValue>) => {
    if (!readOnly) onChange({ ...value, ...patch })
  }

  return (
    <View style={styles.container}>
      <TaskCoreFields
        value={{
          title: value.title,
          description: value.description,
          status: value.status,
          priority: value.priority,
          due_date: value.due_date,
        }}
        onChange={(core) => onChange({ ...value, ...core })}
        readOnly={readOnly}
      />
      <View style={styles.group}>
        <Pressable
          accessibilityRole="radio"
          accessibilityLabel="Assignee: nobody"
          accessibilityState={{ selected: value.assignee_id === null }}
          onPress={() => change({ assignee_id: null })}
          style={[styles.option, value.assignee_id === null && styles.optionSelected]}
        >
          <Text style={value.assignee_id === null ? styles.optionTextSelected : styles.optionText}>
            Nobody
          </Text>
        </Pressable>
        {members.map((member) => {
          const selected = member.user_id === value.assignee_id
          return (
            <Pressable
              key={member.user_id}
              accessibilityRole="radio"
              accessibilityLabel={`Assignee ${member.email}`}
              accessibilityState={{ selected }}
              onPress={() => change({ assignee_id: member.user_id })}
              style={[styles.option, selected && styles.optionSelected]}
            >
              <Text style={selected ? styles.optionTextSelected : styles.optionText}>
                {member.email}
              </Text>
            </Pressable>
          )
        })}
      </View>
      <View style={styles.group}>
        <Pressable
          accessibilityRole="radio"
          accessibilityLabel="Milestone: none"
          accessibilityState={{ selected: value.milestone_id === null }}
          onPress={() => change({ milestone_id: null })}
          style={[styles.option, value.milestone_id === null && styles.optionSelected]}
        >
          <Text style={value.milestone_id === null ? styles.optionTextSelected : styles.optionText}>
            None
          </Text>
        </Pressable>
        {milestones.map((milestone) => {
          const selected = milestone.id === value.milestone_id
          return (
            <Pressable
              key={milestone.id}
              accessibilityRole="radio"
              accessibilityLabel={`Milestone ${milestone.name}`}
              accessibilityState={{ selected }}
              onPress={() => change({ milestone_id: milestone.id })}
              style={[styles.option, selected && styles.optionSelected]}
            >
              <Text style={selected ? styles.optionTextSelected : styles.optionText}>
                {milestone.name}
              </Text>
            </Pressable>
          )
        })}
      </View>
      <TextInput
        style={styles.input}
        placeholder="Tags, separated by commas"
        accessibilityLabel="Tags"
        value={value.tags}
        editable={!readOnly}
        onChangeText={(tags) => change({ tags })}
      />
    </View>
  )
}

const styles = StyleSheet.create({
  container: {
    gap: 12,
  },
  group: {
    flexDirection: 'row',
    flexWrap: 'wrap',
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
  input: {
    borderWidth: 1,
    borderColor: '#d1d5db',
    borderRadius: 6,
    paddingVertical: 8,
    paddingHorizontal: 12,
    fontSize: 16,
  },
})