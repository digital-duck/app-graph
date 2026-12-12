import { Pressable, ScrollView, StyleSheet, Text } from 'react-native';

export type Scope =
  | { type: 'all' }
  | { type: 'personal' }
  | { type: 'project'; id: number };

export function scopeQuery(scope: Scope): { personal?: true; project_id?: number } {
  if (scope.type === 'personal') return { personal: true };
  if (scope.type === 'project') return { project_id: scope.id };
  return {};
}

type ChipProps = {
  label: string;
  text: string;
  selected: boolean;
  onPress: () => void;
};

function Chip({ label, text, selected, onPress }: ChipProps) {
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityLabel={label}
      accessibilityState={{ selected }}
      onPress={onPress}
      style={[styles.chip, selected && styles.chipSelected]}
    >
      <Text style={[styles.chipText, selected && styles.chipTextSelected]}>{text}</Text>
    </Pressable>
  );
}

export function ScopeFilter(props: {
  projects: { id: number; name: string }[];
  value: Scope;
  onChange: (next: Scope) => void;
}) {
  const { projects, value, onChange } = props;
  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      contentContainerStyle={styles.row}
      accessibilityRole="radiogroup"
    >
      <Chip
        label="Scope: All"
        text="All"
        selected={value.type === 'all'}
        onPress={() => onChange({ type: 'all' })}
      />
      <Chip
        label="Scope: Personal"
        text="Personal"
        selected={value.type === 'personal'}
        onPress={() => onChange({ type: 'personal' })}
      />
      {projects.map((project) => (
        <Chip
          key={project.id}
          label={`Scope: ${project.name}`}
          text={project.name}
          selected={value.type === 'project' && value.id === project.id}
          onPress={() => onChange({ type: 'project', id: project.id })}
        />
      ))}
    </ScrollView>
  );
}

export function TagFilter(props: {
  tags: string[];
  value: string | null;
  onChange: (next: string | null) => void;
}) {
  const { tags, value, onChange } = props;
  if (tags.length === 0) return null;
  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      contentContainerStyle={styles.row}
      accessibilityRole="radiogroup"
    >
      <Chip
        label="Tag: all"
        text="All tags"
        selected={value === null}
        onPress={() => onChange(null)}
      />
      {tags.map((tag) => (
        <Chip
          key={tag}
          label={`Tag: ${tag}`}
          text={tag}
          selected={value === tag}
          onPress={() => onChange(tag)}
        />
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  chip: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#c4c4c4',
    backgroundColor: '#ffffff',
  },
  chipSelected: {
    backgroundColor: '#2563eb',
    borderColor: '#2563eb',
  },
  chipText: {
    fontSize: 14,
    color: '#333333',
  },
  chipTextSelected: {
    color: '#ffffff',
  },
});