import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { NOTE_KINDS } from '../notesApi';
import type { NoteKind } from '../notesApi';

export type NoteValue = {
  kind: NoteKind;
  title: string;
  body: string;
  url: string;
  author: string;
  tags: string;
};

type NoteFieldsProps = {
  value: NoteValue;
  onChange: (next: NoteValue) => void;
};

export function NoteFields({ value, onChange }: NoteFieldsProps) {
  return (
    <View style={styles.container}>
      <View style={styles.kindRow}>
        {NOTE_KINDS.map((kind) => {
          const selected = value.kind === kind;
          return (
            <Pressable
              key={kind}
              accessibilityRole="radio"
              accessibilityLabel={`Kind ${kind}`}
              accessibilityState={{ selected }}
              onPress={() => onChange({ ...value, kind })}
              style={[styles.kind, selected && styles.kindSelected]}
            >
              <Text style={selected ? styles.kindTextSelected : styles.kindText}>{kind}</Text>
            </Pressable>
          );
        })}
      </View>
      <TextInput
        style={styles.input}
        placeholder="Title"
        accessibilityLabel="Title"
        value={value.title}
        onChangeText={(title) => onChange({ ...value, title })}
      />
      <TextInput
        style={[styles.input, styles.body]}
        placeholder="Body"
        accessibilityLabel="Body"
        multiline
        textAlignVertical="top"
        value={value.body}
        onChangeText={(body) => onChange({ ...value, body })}
      />
      <TextInput
        style={styles.input}
        placeholder="https://"
        accessibilityLabel="Url"
        autoCapitalize="none"
        autoCorrect={false}
        keyboardType="url"
        value={value.url}
        onChangeText={(url) => onChange({ ...value, url })}
      />
      <TextInput
        style={styles.input}
        placeholder="Author"
        accessibilityLabel="Author"
        value={value.author}
        onChangeText={(author) => onChange({ ...value, author })}
      />
      <TextInput
        style={styles.input}
        placeholder="Tags, separated by commas"
        accessibilityLabel="Tags"
        autoCapitalize="none"
        value={value.tags}
        onChangeText={(tags) => onChange({ ...value, tags })}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 12,
  },
  kindRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  kind: {
    borderWidth: 1,
    borderColor: '#9ca3af',
    borderRadius: 16,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  kindSelected: {
    backgroundColor: '#2563eb',
    borderColor: '#2563eb',
  },
  kindText: {
    color: '#111827',
  },
  kindTextSelected: {
    color: '#ffffff',
  },
  input: {
    borderWidth: 1,
    borderColor: '#d1d5db',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 16,
  },
  body: {
    minHeight: 100,
  },
});