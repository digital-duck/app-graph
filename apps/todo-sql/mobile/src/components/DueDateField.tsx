// src/components/DueDateField.tsx
import { Pressable, StyleSheet, Text, View } from 'react-native'
import { DateTimePickerAndroid } from '@react-native-community/datetimepicker'
import { today } from '../labels'

type DueDateFieldProps = {
  value: string | null
  onChange: (value: string | null) => void
  label?: string
}

function parseLocalDate(value: string): Date {
  const [year, month, day] = value.split('-').map(Number)
  return new Date(year, month - 1, day)
}

export function DueDateField({ value, onChange, label = 'due date' }: DueDateFieldProps) {
  const openPicker = () => {
    DateTimePickerAndroid.open({
      mode: 'date',
      value: parseLocalDate(value ?? today()),
      onChange: (event, date) => {
        if (event.type === 'set' && date) {
          onChange(today(date))
        }
      },
    })
  }

  return (
    <View style={styles.row}>
      <Text style={styles.value}>{value === null ? `No ${label}` : value}</Text>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`Pick ${label}`}
        onPress={openPicker}
        style={styles.button}
      >
        <Text style={styles.buttonText}>Pick date</Text>
      </Pressable>
      {value !== null && (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={`Clear ${label}`}
          onPress={() => onChange(null)}
          style={styles.button}
        >
          <Text style={styles.buttonText}>Clear</Text>
        </Pressable>
      )}
    </View>
  )
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  value: {
    flex: 1,
    fontSize: 16,
  },
  button: {
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
  },
  buttonText: {
    fontSize: 14,
  },
})