import type { ReactNode } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import type { TaskStatus } from '../tasksApi';
import { STATUSES, STATUS_NAMES } from '../labels';
import { Dropdown } from './Dropdown';
import type { DropdownOption } from './Dropdown';

type TaskFiltersProps = {
  status: TaskStatus | undefined;
  onStatusChange: (status: TaskStatus | undefined) => void;
  showDone: boolean;
  onShowDoneChange: (showDone: boolean) => void;
  children?: ReactNode;
};

const STATUS_OPTIONS: DropdownOption[] = [
  { value: '', label: 'All' },
  ...STATUSES.map((value) => ({ value, label: STATUS_NAMES[value] })),
];

function toStatus(value: string): TaskStatus | undefined {
  return STATUSES.find((candidate) => candidate === value);
}

export function TaskFilters({
  status,
  onStatusChange,
  showDone,
  onShowDoneChange,
  children,
}: TaskFiltersProps) {
  return (
    <View style={styles.row}>
      <Dropdown
        label="Status"
        options={STATUS_OPTIONS}
        value={status ?? ''}
        onChange={(value) => onStatusChange(toStatus(value))}
      />
      <Pressable
        accessibilityRole="checkbox"
        accessibilityLabel="Show done tasks"
        accessibilityState={{ checked: showDone }}
        onPress={() => onShowDoneChange(!showDone)}
        style={styles.checkbox}
      >
        <View style={[styles.box, showDone && styles.boxChecked]}>
          {showDone && <Text style={styles.tick}>✓</Text>}
        </View>
        <Text style={styles.checkboxText}>Show done</Text>
      </Pressable>
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: 12,
    paddingVertical: 8,
    paddingHorizontal: 12,
  },
  checkbox: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingVertical: 6,
  },
  box: {
    width: 20,
    height: 20,
    borderWidth: 1,
    borderColor: '#9a9a9a',
    borderRadius: 4,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#ffffff',
  },
  boxChecked: {
    backgroundColor: '#1a56db',
    borderColor: '#1a56db',
  },
  tick: {
    color: '#ffffff',
    fontSize: 14,
    lineHeight: 16,
  },
  checkboxText: {
    fontSize: 14,
    color: '#222222',
  },
});