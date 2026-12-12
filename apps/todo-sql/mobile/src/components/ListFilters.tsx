import { Pressable, StyleSheet, Text, View } from 'react-native';

type TagFilterProps = {
  tags: string[];
  value: string | null;
  onChange: (next: string | null) => void;
};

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

export function TagFilter({ tags, value, onChange }: TagFilterProps) {
  if (tags.length === 0) {
    return null;
  }

  return (
    <View style={styles.row} accessibilityRole="radiogroup">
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
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  chip: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: '#9ca3af',
    backgroundColor: '#ffffff',
  },
  chipSelected: {
    backgroundColor: '#2563eb',
    borderColor: '#2563eb',
  },
  chipText: {
    fontSize: 13,
    color: '#374151',
  },
  chipTextSelected: {
    color: '#ffffff',
  },
});